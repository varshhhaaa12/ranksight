"""The audit pipeline: runs every stage in order and records live progress.

The frontend polls /api/audits/{id}/status to draw the pipeline: which stage is running,
how long each took, live counters (pages discovered/crawled, links checked) and an activity log.
A failure inside one stage is contained where possible (e.g. AI or PageSpeed failing does not
stop the audit); only an unreachable website stops it, and that is reported as a crawl failure.
"""
import asyncio
import time
import uuid
from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx

from . import ai_service, database, insights, pagespeed, scoring, severity
from .analyzers import alt_text, broken_links, headings, performance, title_meta
from .analyzers.base import AuditContext
from .config import CrawlSettings, pagespeed_enabled
from .crawler import Crawler, SiteUnreachable
from .issues import METRICS
from .url_validator import ValidatedURL

SCHEMA_VERSION = "1.0"
STAGES = [
    ("validate", "Validate & secure URL", "Format check, DNS lookup and SSRF protection"),
    ("robots", "Read robots.txt", "Respect the site's crawl rules and crawl-delay"),
    ("crawl", "Crawl website", "Breadth-first crawl of internal pages, timing each response"),
    ("links", "Verify internal links", "Check every internal link for 4xx/5xx errors, with retries"),
    ("analyze", "Run 5 metric analyzers", "Titles & meta · Broken links · Performance · Alt text · Headings"),
    ("pagespeed", "Core Web Vitals (optional)", "Google PageSpeed Insights lab data for the home page"),
    ("score", "Calculate SEO score", "Deterministic weighted scoring — important metrics count more"),
    ("classify", "Classify severity & evidence", "Rule-based severity, root causes and evidence"),
    ("ai", "Generate AI solutions", "LLM writes fixes from verified findings; code validates them"),
    ("project", "Simulate projected score", "Same scoring engine with fixes assumed applied"),
    ("plan", "Build action plan", "Group, prioritise and order actions for the team"),
    ("save", "Save report", "Store in audit history (SQLite)"),
]
ANALYZERS = [("title_meta", title_meta), ("broken_links", broken_links), ("performance", performance),
             ("alt_text", alt_text), ("headings", headings)]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Job:
    def __init__(self, target: ValidatedURL, settings: CrawlSettings):
        self.id = uuid.uuid4().hex[:12]
        self.target = target
        self.settings = settings
        self.created = now_iso()
        self.state = "running"
        self.error: dict | None = None
        self.stages = {k: {"key": k, "label": l, "detail": d, "status": "pending", "started": None,
                           "ended": None, "duration_ms": None, "note": ""} for k, l, d in STAGES}
        self.events: list[dict] = []
        self.feed: list[dict] = []
        self.counters = {"discovered": 0, "crawled": 0, "html": 0, "failed": 0, "queued": 0,
                         "links_total": 0, "links_checked": 0, "links_to_request": 0, "broken": 0, "issues": 0}
        self.current: str | None = None
        self.t0 = time.monotonic()
        self.report: dict | None = None

    # ----- progress helpers -----
    def log(self, msg: str, level: str = "info") -> None:
        self.events.append({"n": len(self.events), "t": round(time.monotonic() - self.t0, 2), "level": level,
                            "stage": self.current, "msg": msg})

    def start(self, key: str) -> None:
        self.current = key
        st = self.stages[key]
        st["status"], st["started"] = "running", time.monotonic()
        self.log(f"▶ {st['label']}")

    def finish(self, key: str, note: str = "", status: str = "done") -> None:
        st = self.stages[key]
        st["status"], st["note"], st["ended"] = status, note, time.monotonic()
        st["duration_ms"] = round((st["ended"] - (st["started"] or st["ended"])) * 1000)
        self.log(f"✓ {st['label']}" + (f" — {note}" if note else ""), "success" if status == "done" else "warn")

    def progress_pct(self) -> int:
        weights = {"crawl": 35, "links": 15, "ai": 20}
        total = sum(weights.get(k, 3) for k in self.stages)
        done = 0.0
        for k, st in self.stages.items():
            w = weights.get(k, 3)
            if st["status"] in ("done", "skipped", "failed"):
                done += w
            elif st["status"] == "running":
                if k == "crawl":
                    done += w * min(1, self.counters["crawled"] / max(1, self.settings.max_pages))
                elif k == "links" and self.counters["links_to_request"]:
                    done += w * self.counters["links_checked"] / self.counters["links_to_request"]
                else:
                    done += w * 0.3
        return 100 if self.state == "completed" else min(99, round(100 * done / total))

    def on_crawler_event(self, kind: str, p: dict) -> None:
        if kind == "robots":
            self.log(f"robots.txt {'found' if p['found'] else 'not found — everything allowed'}"
                     + (f", crawl-delay {p['crawl_delay']}s respected" if p.get("crawl_delay") else ""))
        elif kind == "page":
            self.feed.append({**p, "n": len(self.feed), "t": round(time.monotonic() - self.t0, 2)})
            path = urlsplit(p["url"]).path or "/"
            if p["error"]:
                self.log(f"✗ {path} — {p['error']}", "error")
            else:
                self.log(f"GET {path} → {p['status']} in {p['ms']:.0f} ms (depth {p['depth']})",
                         "info" if (p["status"] or 0) < 400 else "warn")
        elif kind == "progress":
            self.counters.update(p)
        elif kind == "links_start":
            self.counters["links_total"], self.counters["links_to_request"] = p["total"], p["to_request"]
            self.log(f"{p['total']} unique internal links found; {p['total'] - p['to_request']} already verified by the crawl, "
                     f"{p['to_request']} to request")
        elif kind == "links_progress":
            self.counters["links_checked"], self.counters["broken"] = p["checked"], p["broken"]
        elif kind == "log":
            self.log(p["msg"], p.get("level", "info"))

    def status(self, since: int = 0) -> dict:
        stages = []
        for st in self.stages.values():
            s = {k: v for k, v in st.items() if k not in ("started", "ended")}
            if st["status"] == "running" and st["started"]:
                s["duration_ms"] = round((time.monotonic() - st["started"]) * 1000)
            stages.append(s)
        return {"id": self.id, "state": self.state, "site": vars(self.target), "created": self.created,
                "elapsed_s": round(time.monotonic() - self.t0, 1), "progress": self.progress_pct(),
                "current_stage": self.current, "stages": stages, "counters": self.counters,
                "events": self.events[since:], "next": len(self.events), "feed": self.feed[-40:], "error": self.error}


JOBS: dict[str, Job] = {}


async def run_audit(job: Job, transport: httpx.AsyncBaseTransport | None = None, llm=None) -> dict | None:
    t = job.target
    try:
        # 1. validate (format + DNS checked by the API before the job starts)
        job.start("validate")
        job.finish("validate", f"{t.host} is a public website")

        # 2-3. robots + crawl
        crawler = Crawler(job.settings, emit=job.on_crawler_event, transport=transport)
        job.start("robots")
        robots_started = True

        def emit(kind, p):
            nonlocal robots_started
            job.on_crawler_event(kind, p)
            if kind == "robots" and robots_started:
                robots_started = False
                job.finish("robots", "rules loaded" if p["found"] else "no robots.txt (all allowed)")
                job.start("crawl")
        crawler.emit = emit
        crawl = await crawler.crawl(t.url)
        c = job.counters
        job.finish("crawl", f"{len(crawl.html_pages())} pages analysed, {len(crawl.failed_pages())} failed, "
                            f"{crawl.discovered} discovered in {crawl.elapsed_s}s")
        if crawl.limit_reached:
            job.log(f"Page limit ({job.settings.max_pages}) or depth limit reached — more pages exist than were audited.", "warn")

        # 4. links
        job.start("links")
        await crawler.verify_links(crawl)
        cats = [lc.category for lc in crawl.link_checks.values()]
        job.finish("links", f"{len(cats)} links: {cats.count('broken')} broken, {cats.count('redirect')} redirects, "
                            f"{cats.count('unverified')} unverified")

        # 5. analyzers
        job.start("analyze")
        ctx = AuditContext(crawl=crawl)
        metrics, issue_objs = {}, []
        for key, module in ANALYZERS:
            m, found = module.analyze(ctx)
            m["name"] = METRICS[key]
            metrics[key] = m
            issue_objs += found
            job.log(f"{METRICS[key]}: {m['headline']} · {len(found)} issue(s)")
            await asyncio.sleep(0)
        job.finish("analyze", f"{len(issue_objs)} issues across 5 metrics")

        # 6. optional PageSpeed
        if pagespeed_enabled():
            job.start("pagespeed")
            try:
                metrics["performance"]["pagespeed"] = await pagespeed.run(crawl.start_url)
                job.finish("pagespeed", f"Lighthouse performance {metrics['performance']['pagespeed']['performance_score']}/100 (mobile)")
            except Exception as exc:     # optional enrichment: never fails the audit
                job.finish("pagespeed", f"unavailable ({type(exc).__name__})", status="skipped")
        else:
            job.stages["pagespeed"].update(status="skipped", note="disabled (set ENABLE_PAGESPEED=true)")

        # 8 before 7: severity needs page importance; score gains need issues as dicts
        important = severity.key_pages(crawl.html_pages(), crawl.link_sources)
        severity.classify(issue_objs, important, len(crawl.html_pages()))
        issues = [i.to_dict() for i in issue_objs]

        job.start("score")
        score = scoring.compute(metrics, issues)
        scoring.annotate_gains(metrics, issues)
        job.finish("score", f"{score['overall']:g}/100 — {score['band']['label']}")

        job.start("classify")
        counts = {s: sum(1 for i in issues if i["severity"] == s) for s in ("critical", "high", "medium", "low")}
        c["issues"] = len(issues)
        job.finish("classify", " · ".join(f"{v} {k}" for k, v in counts.items()) + f" · key pages: {len(important)}")

        # 9. AI
        job.start("ai")
        ai = await ai_service.recommend(issues, t.domain, **({"llm": llm} if llm else {}), log=lambda m: job.log(m, "warn"))
        if ai["ai_written"]:
            job.finish("ai", f"{ai['ai_written']} AI fixes ({', '.join(ai['models'])}), {ai['fallback']} rule-based")
        else:
            job.finish("ai", "AI unavailable — rule-based fixes used" + (f" ({ai['reason']})" if ai.get("reason") else ""), status="skipped")

        # 10. projection
        job.start("project")
        all_fixable = {i["id"] for i in issues if i["projectable"] and i["affects_score"]}
        projection = scoring.project(metrics, issues, all_fixable)
        job.finish("project", f"{projection['current']['overall']:g} → {projection['projected']['overall']:g} if all simulated fixes are applied")

        # 11. plan + comparisons
        job.start("plan")
        comparisons = [cmp for i in issues if (cmp := insights.comparison(i))]
        for i in issues:
            i["impact_analysis"] = insights.impact(i)
        plan = insights.action_plan(metrics, issues)
        crawl_info = {
            "discovered": crawl.discovered, "crawled": len(crawl.pages), "analysed": len(crawl.html_pages()),
            "failed": len(crawl.failed_pages()), "elapsed_s": crawl.elapsed_s, "robots_found": crawl.robots_found,
            "robots_blocked": crawl.robots_blocked[:20], "limit_reached": crawl.limit_reached,
            "links_not_checked": crawl.links_not_checked, "key_pages": important,
            "failures": [{"url": p.url, "status": p.status, "error": p.error or f"HTTP {p.status}"} for p in crawl.failed_pages()],
            "pages": [{"url": p.final_url, "requested": p.url, "status": p.status, "depth": p.depth, "redirected": p.redirected,
                       "ttfb_ms": p.ttfb_ms, "total_ms": p.total_ms, "analysed": p.ok_html, "error": p.error,
                       "content_type": p.content_type.split(";")[0]} for p in crawl.pages],
        }
        summary = insights.executive_summary(t.site_name, score, counts, crawl_info, metrics, plan, projection)
        job.finish("plan", f"{plan['total_actions']} actions in 3 priority groups")

        # 12. save
        job.start("save")
        report = {
            "id": job.id, "schema_version": SCHEMA_VERSION, "status": "completed",
            "site": {"name": t.site_name, "url": t.url, "domain": t.domain, "final_url": crawl.start_url},
            "started_at": job.created, "finished_at": now_iso(), "duration_s": round(time.monotonic() - job.t0, 1),
            "settings": {"max_pages": job.settings.max_pages, "max_depth": job.settings.max_depth,
                         "concurrency": job.settings.concurrency, "delay_s": job.settings.delay},
            "summary": summary, "crawl": crawl_info, "score": score, "metrics": metrics, "issues": issues,
            "severity_counts": counts, "comparisons": comparisons, "projection": projection,
            "action_plan": plan, "ai": ai,
        }
        database.save(report)
        job.finish("save", f"audit {job.id} stored")
        report["pipeline"] = [{k: v for k, v in s.items() if k not in ("started", "ended")} for s in job.stages.values()]
        database.save(report)
        job.report = report
        job.state = "completed"
        job.current = None
        job.log("Audit complete ✔", "success")
        return report
    except SiteUnreachable as exc:
        return _fail(job, "site_unreachable", f"The website could not be reached: {exc}")
    except Exception as exc:          # unexpected bug: report it instead of hanging the UI
        return _fail(job, "internal_error", f"Unexpected error: {type(exc).__name__}: {exc}")


def _fail(job: Job, code: str, message: str) -> None:
    if job.current:
        job.stages[job.current]["status"] = "failed"
        job.stages[job.current]["note"] = message
    for st in job.stages.values():
        if st["status"] == "pending":
            st["status"] = "skipped"
    job.state, job.error = "failed", {"code": code, "message": message}
    job.log(message, "error")
    try:
        database.save_failed(job.id, job.target.url, job.target.domain, job.target.site_name, job.created, job.error)
    except Exception:
        pass
    return None


def compare(a: dict, b: dict) -> dict:
    """Compare two audits of the same site (a = older, b = newer)."""
    if a["started_at"] > b["started_at"]:
        a, b = b, a
    ka = {i["key"]: i for i in a["issues"]}
    kb = {i["key"]: i for i in b["issues"]}
    pick = lambda i: {"id": i["id"], "title": i["title"], "page_url": i["page_url"], "severity": i["severity"], "metric": i["metric"]}
    return {
        "older": {"id": a["id"], "date": a["started_at"], "score": a["score"]["overall"], "pages": a["crawl"]["analysed"]},
        "newer": {"id": b["id"], "date": b["started_at"], "score": b["score"]["overall"], "pages": b["crawl"]["analysed"]},
        "score_change": round(b["score"]["overall"] - a["score"]["overall"], 1),
        "metrics": [{"key": k, "name": METRICS[k], "older": a["score"]["metrics"][k]["score"], "newer": b["score"]["metrics"][k]["score"]}
                    for k in METRICS],
        "resolved": [pick(ka[k]) for k in ka.keys() - kb.keys()],
        "new": [pick(kb[k]) for k in kb.keys() - ka.keys()],
        "persisting": len(ka.keys() & kb.keys()),
        "note": "Issues are matched by type + page (+ link). Pages crawled in only one of the audits can appear as resolved/new."
                + (" ⚠ These audits were scored with different metric weights, so compare the metric scores rather than the overall score."
                   if weights_of(a) != weights_of(b) else ""),
        "weights_changed": weights_of(a) != weights_of(b),
    }


def weights_of(report: dict) -> dict:
    """Audits saved before weighted scoring have no 'weights' entry: they used 20 points per metric."""
    return report["score"].get("weights") or {k: 20 for k in METRICS}
