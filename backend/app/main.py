"""HTTP API + static frontend.

Endpoints (full docs at /docs):
  POST /api/audits                      start an audit (202) -> {id, status_url}
  GET  /api/audits/{id}/status          live pipeline state (polled by the UI)
  GET  /api/audits/{id}                 full report JSON
  POST /api/audit                       run an audit synchronously and return the full JSON report
  GET  /api/audits                      audit history
  POST /api/audits/{id}/projection      projected score for a chosen set of fixes
  POST /api/audits/{id}/issues/{iid}/ai generate an AI fix for one issue on demand
  GET  /api/compare?a=ID&b=ID           compare two audits of the same site
  GET  /api/health                      service + AI configuration status
"""
import asyncio
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import ai_service, database, insights, pipeline, scoring
from .config import ROOT, CrawlSettings
from .schemas import AuditRequest, ProjectionRequest
from .url_validator import InvalidURL, UnsafeURL, resolve_public, validate_format

app = FastAPI(title="RankSight — AI Marketing Intelligence Assistant", version="1.0",
              description="Crawls a product website, measures five SEO metrics, scores them deterministically and "
                          "uses an LLM only to write fixes for verified findings.")
FRONTEND = ROOT / "frontend"
TEST_SETTINGS: dict = {}     # tests inject a mock transport / LLM here


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


@app.exception_handler(RequestValidationError)
async def validation_handler(_req: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(p) for p in first.get("loc", []) if p != "body")
    if first.get("type") == "missing" and field == "url":
        return error(422, "missing_url", "The request body must include a 'url' field, e.g. {\"url\": \"https://www.notion.com\"}.")
    if first.get("type") in ("json_invalid", "model_attributes_type", "dict_type"):
        return error(422, "invalid_body", "Send a JSON object, e.g. {\"url\": \"https://www.notion.com\"}.")
    return error(422, "invalid_input", f"{field or 'body'}: {first.get('msg', 'invalid value')}")


@app.exception_handler(HTTPException)
async def http_handler(_req: Request, exc: HTTPException):
    if isinstance(exc.detail, dict):
        return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})
    return error(exc.status_code, "error", str(exc.detail))


async def _prepare(req: AuditRequest):
    try:
        target = validate_format(req.url)
        if not TEST_SETTINGS.get("allow_private"):
            await resolve_public(target.host)
    except UnsafeURL as exc:
        raise HTTPException(400, {"code": "unsafe_url", "message": str(exc)})
    except InvalidURL as exc:
        raise HTTPException(400, {"code": "invalid_url", "message": str(exc)})
    s = CrawlSettings()
    if req.max_pages:
        s.max_pages = req.max_pages
    if req.max_depth is not None:
        s.max_depth = req.max_depth
    s.allow_private_hosts = bool(TEST_SETTINGS.get("allow_private"))
    for k in ("delay", "timeout", "time_budget"):
        if k in TEST_SETTINGS:
            setattr(s, k, TEST_SETTINGS[k])
    return target, s


def _run(job):
    return pipeline.run_audit(job, transport=TEST_SETTINGS.get("transport"), llm=TEST_SETTINGS.get("llm"))


@app.post("/api/audits", status_code=202)
async def start_audit(req: AuditRequest):
    target, settings = await _prepare(req)
    job = pipeline.Job(target, settings)
    pipeline.JOBS[job.id] = job
    job.task = asyncio.create_task(_run(job))
    return {"id": job.id, "status_url": f"/api/audits/{job.id}/status", "report_url": f"/api/audits/{job.id}",
            "site": vars(target)}


@app.post("/api/audit")
async def audit_sync(req: AuditRequest):
    """Runs the full audit and returns the report in one response (may take 1-3 minutes)."""
    target, settings = await _prepare(req)
    job = pipeline.Job(target, settings)
    pipeline.JOBS[job.id] = job
    report = await _run(job)
    if report is None:
        status = 502 if job.error["code"] == "site_unreachable" else 500
        if "Timed out" in job.error["message"]:
            status = 504
        raise HTTPException(status, job.error)
    return report


@app.get("/api/audits/{audit_id}/status")
async def audit_status(audit_id: str, since: int = 0):
    job = pipeline.JOBS.get(audit_id)
    if job:
        return job.status(since)
    report = database.load(audit_id)
    if report:
        return {"id": audit_id, "state": "completed", "progress": 100, "stages": report.get("pipeline", []),
                "events": [], "next": 0, "feed": [], "error": None, "site": report["site"]}
    raise HTTPException(404, {"code": "not_found", "message": f"No audit with id {audit_id}"})


def _report_or_404(audit_id: str) -> dict:
    job = pipeline.JOBS.get(audit_id)
    if job and job.state == "running":
        raise HTTPException(409, {"code": "in_progress", "message": "The audit is still running."})
    if job and job.state == "failed":
        raise HTTPException(422, job.error)
    report = (job.report if job else None) or database.load(audit_id)
    if not report:
        raise HTTPException(404, {"code": "not_found", "message": f"No completed audit with id {audit_id}"})
    return report


@app.get("/api/audits/{audit_id}")
async def get_report(audit_id: str):
    return _report_or_404(audit_id)


@app.get("/api/audits")
async def list_audits(limit: int = 50):
    return {"audits": database.history(min(max(limit, 1), 200))}


@app.post("/api/audits/{audit_id}/projection")
async def projection(audit_id: str, body: ProjectionRequest):
    r = _report_or_404(audit_id)
    return scoring.project(r["metrics"], r["issues"], set(body.issue_ids))


@app.post("/api/audits/{audit_id}/issues/{issue_id}/ai")
async def ai_for_issue(audit_id: str, issue_id: str):
    r = _report_or_404(audit_id)
    issue = next((i for i in r["issues"] if i["id"] == issue_id), None)
    if not issue:
        raise HTTPException(404, {"code": "not_found", "message": f"No issue {issue_id} in this audit"})
    llm = TEST_SETTINGS.get("llm")
    rec = await ai_service.recommend_one(issue, r["site"]["domain"], **({"llm": llm} if llm else {}))
    issue["recommendation"] = rec
    issue["impact_analysis"] = insights.impact(issue)
    r["comparisons"] = [c for i in r["issues"] if (c := insights.comparison(i))]
    database.save(r)
    return {"issue": issue, "comparison": insights.comparison(issue)}


@app.get("/api/compare")
async def compare(a: str, b: str):
    ra, rb = _report_or_404(a), _report_or_404(b)
    if ra["site"]["domain"] != rb["site"]["domain"]:
        raise HTTPException(400, {"code": "different_sites", "message": "Only audits of the same website can be compared."})
    return pipeline.compare(ra, rb)


@app.get("/api/health")
async def health():
    return {"status": "ok", "ai": ai_service.ai_status(), "defaults": vars(CrawlSettings())}


# ---------- frontend ----------
app.mount("/static", StaticFiles(directory=FRONTEND), name="static")


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(Path(FRONTEND) / "index.html")
