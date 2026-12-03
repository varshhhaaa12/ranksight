"""AI recommendation service (Gemini or Groq).

Guardrails - the LLM never decides facts:
1. It only receives findings our crawler verified (measured values, current content, evidence).
2. It must answer in a fixed JSON shape; the reply is validated field by field.
3. Proposed content is CHECKED BY CODE: a proposed title must be 30-60 chars, a meta description
   70-160 chars, a replacement link must be one of the pages we verified as HTTP 200.
4. Any failure (no key, timeout, overloaded model, invalid JSON) -> try the next model -> fall back
   to rule-based recommendations. The audit itself never depends on the AI.
"""
import asyncio
import json
import os
import re
import time

import httpx

from .config import transport_kwargs
from .rules_fallback import corrected_outline, rule_recommendation

DEFAULT_MODELS = {"gemini": "gemini-3.8-flash", "groq": "llama-3.3-70b-versatile"}
BATCH_SIZE = 6
TIME_BUDGET = 100          # seconds for the whole AI stage
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}

PROMPT = """You are a senior SEO consultant writing fixes for a marketing team.
Below are SEO issues that a crawler has VERIFIED on the website {site}. Measurements are facts - do not change them.

For EACH issue return one recommendation. Reply with JSON only, exactly this shape:
{{"recommendations": [{{
  "issue_id": "<id from input>",
  "solution": "<one clear sentence: what to do>",
  "why": "<why this fix suits THIS page, referencing its current content>",
  "steps": ["<step 1>", "<step 2>", "<step 3>"],
  "proposed": <corrected content or null>,
  "benefit_seo": "<potential SEO benefit, cautious wording>",
  "benefit_ux": "<potential user-experience benefit>",
  "assumptions": "<what you assumed about the page/business>"
}}]}}

What to put in "proposed":
- title issues: {{"kind": "title", "value": "<new title, 30-60 characters, unique, main topic first>"}}
- meta description issues: {{"kind": "meta", "value": "<new description, 70-160 characters, ends with a soft call to action>"}}
- alt_missing / alt_poor: {{"kind": "alt", "value": [{{"src": "<image src from input>", "alt": "<descriptive alt text>"}}]}} (infer from file name, page title and headings; say so in assumptions)
- h1_missing: {{"kind": "h1", "value": "<proposed H1 text>"}}
- broken_link: {{"kind": "link", "value": "<one URL copied exactly from 'candidates'>"}} or null if no candidates fit. NEVER invent URLs.
- performance and heading-structure issues: null

Rules: 2-5 short steps a non-developer can follow or delegate. Never promise rankings, traffic or revenue; use "may", "can", "is likely to".
Do not invent statistics or numbers. Write for a marketing manager, plain English.

Issues:
{issues}
"""


class AIError(Exception):
    def __init__(self, msg: str, fatal: bool = False):
        super().__init__(msg)
        self.fatal = fatal


def provider() -> str:
    return os.getenv("LLM_PROVIDER", "gemini").strip().lower()


def models_to_try() -> list[str]:
    main = os.getenv("LLM_MODEL") or DEFAULT_MODELS.get(provider(), "")
    extra = [m.strip() for m in os.getenv("LLM_FALLBACK_MODELS", "").split(",") if m.strip()]
    if provider() != "gemini":
        extra = []
    return list(dict.fromkeys(m for m in [main, *extra] if m))


def ai_status() -> dict:
    p = provider()
    if p == "none":
        return {"enabled": False, "provider": "none", "reason": "LLM_PROVIDER=none"}
    if p not in DEFAULT_MODELS:
        return {"enabled": False, "provider": p, "reason": f"unknown provider {p!r}"}
    if not os.getenv(f"{p.upper()}_API_KEY"):
        return {"enabled": False, "provider": p, "reason": f"{p.upper()}_API_KEY is not set"}
    return {"enabled": True, "provider": p, "models": models_to_try()}


async def call_llm(prompt: str, model: str) -> str:
    st = ai_status()
    if not st["enabled"]:
        raise AIError(st["reason"], fatal=True)
    key = os.getenv(f"{st['provider'].upper()}_API_KEY")
    async with httpx.AsyncClient(transport=httpx.AsyncHTTPTransport(**transport_kwargs()), timeout=45) as client:
        try:
            if st["provider"] == "gemini":
                r = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": key},
                    json={"contents": [{"parts": [{"text": prompt}]}],
                          "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3}})
                r.raise_for_status()
                return r.json()["candidates"][0]["content"]["parts"][0]["text"]
            r = await client.post("https://api.groq.com/openai/v1/chat/completions",
                                  headers={"Authorization": f"Bearer {key}"},
                                  json={"model": model, "temperature": 0.3, "response_format": {"type": "json_object"},
                                        "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            raise AIError(f"HTTP {code} from {st['provider']}", fatal=code in (400, 401, 403) and "key" in exc.response.text.lower())
        except httpx.TimeoutException:
            raise AIError("request timed out")
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
            raise AIError(f"bad response ({type(exc).__name__})")


# ---------------- payload & validation ----------------
def payload(issue: dict) -> dict:
    x = issue["extra"]
    item = {"id": issue["id"], "type": issue["type"], "problem": issue["title"], "page": issue["page_url"],
            "measured": issue["measured"], "expected": issue["expected"]}
    keep = ("current_title", "current_meta", "h1", "duplicates", "page_title", "images", "broken_url", "status",
            "link_text", "candidates", "outline", "ttfb_ms", "total_ms", "h1_texts", "skips")
    for k in keep:
        if x.get(k) not in (None, [], ""):
            v = x[k]
            item[k] = v[:12] if k == "outline" else v
    return item


def check_proposal(issue: dict, proposed) -> tuple[dict | None, dict | None]:
    """Returns (proposed_or_None, check_result). Deterministic verification of AI output."""
    if not isinstance(proposed, dict) or "value" not in proposed:
        return None, None
    kind, value = proposed.get("kind"), proposed["value"]
    t = issue["type"]
    if t.startswith("title_") and kind == "title" and isinstance(value, str):
        n = len(value.strip())
        return {"kind": "title", "value": value.strip()}, {"passed": 30 <= n <= 60, "detail": f"{n} characters (rule: 30–60)"}
    if t.startswith("meta_") and kind == "meta" and isinstance(value, str):
        n = len(value.strip())
        return {"kind": "meta", "value": value.strip()}, {"passed": 70 <= n <= 160, "detail": f"{n} characters (rule: 70–160)"}
    if t in ("alt_missing", "alt_poor") and kind == "alt" and isinstance(value, list):
        known = {i["src"] for i in issue["extra"].get("images", [])}
        good = [{"src": v["src"], "alt": str(v["alt"]).strip()} for v in value
                if isinstance(v, dict) and v.get("src") in known and str(v.get("alt", "")).strip()]
        if not good:
            return None, None
        ok = all(len(v["alt"]) <= 125 for v in good)
        return {"kind": "alt", "value": good}, {"passed": ok, "detail": f"{len(good)} alt texts for verified images, each ≤ 125 chars" if ok else "some alt texts exceed 125 characters"}
    if t == "h1_missing" and kind == "h1" and isinstance(value, str) and value.strip():
        return {"kind": "h1", "value": value.strip()}, {"passed": True, "detail": "single H1 proposed"}
    if t == "broken_link" and kind == "link":
        cands = issue["extra"].get("candidates", [])
        if value in cands:
            return {"kind": "link", "value": value}, {"passed": True, "detail": "destination verified as HTTP 200 during this crawl"}
        return None, {"passed": False, "detail": "AI suggested a URL we did not verify — discarded"}
    return None, None


def validate(raw: str, sent: list[dict], issues_by_id: dict) -> dict[str, dict]:
    try:
        data = json.loads(re.sub(r"^```(json)?|```$", "", raw.strip()))
    except json.JSONDecodeError as exc:
        raise AIError(f"reply is not valid JSON ({exc.msg})")
    recs = data.get("recommendations") if isinstance(data, dict) else None
    if not isinstance(recs, list):
        raise AIError("reply has no 'recommendations' list")
    ids = {s["id"] for s in sent}
    out = {}
    for r in recs:
        if not isinstance(r, dict) or r.get("issue_id") not in ids:
            continue
        sol, steps = r.get("solution"), r.get("steps")
        if not isinstance(sol, str) or not sol.strip() or not isinstance(steps, list) or not steps:
            continue
        issue = issues_by_id[r["issue_id"]]
        proposed, check = check_proposal(issue, r.get("proposed"))
        if issue["type"] in ("heading_skip", "h1_multiple") and issue["extra"].get("outline"):
            proposed = {"kind": "headings", "value": corrected_outline(issue["extra"]["outline"])}
            check = {"passed": True, "detail": "outline re-levelled by code (text unchanged)"}
        out[r["issue_id"]] = {
            "solution": sol.strip(), "why": str(r.get("why", "")).strip(),
            "steps": [str(s).strip() for s in steps if str(s).strip()][:6],
            "proposed": proposed, "check": check,
            "benefit_seo": str(r.get("benefit_seo", "")).strip() or issue["impact"]["seo"],
            "benefit_ux": str(r.get("benefit_ux", "")).strip() or issue["impact"]["ux"],
            "assumptions": str(r.get("assumptions", "")).strip(),
        }
    if not out:
        raise AIError("reply contained no usable recommendations")
    return out


async def _batch(batch: list[dict], site: str, issues_by_id: dict, llm, deadline: float, log) -> tuple[dict, str | None, list[str]]:
    sent = [payload(i) for i in batch]
    prompt = PROMPT.format(site=site, issues=json.dumps(sent, indent=1, ensure_ascii=False))
    errors = []
    attempts = [m for model in models_to_try() for m in (model, model)]   # each model gets one retry
    for n, model in enumerate(attempts):
        if time.monotonic() > deadline:
            errors.append("time budget used up")
            break
        if n % 2 == 1 and not (errors and ("503" in errors[-1] or "429" in errors[-1] or "timed out" in errors[-1])):
            continue                     # only retry the same model for overload / rate-limit / timeout
        try:
            return validate(await llm(prompt, model), sent, issues_by_id), model, errors
        except AIError as exc:
            errors.append(f"{model}: {exc}")
            log(f"AI batch ({', '.join(s['id'] for s in sent)}) — {model} failed: {exc}")
            if exc.fatal:
                break
            if n % 2 == 0:
                await asyncio.sleep(2)
    return {}, None, errors


def pick_for_ai(issues: list[dict], limit: int) -> list[dict]:
    """Highest severity first; content issues (where AI can write something) before performance."""
    content_first = {"performance": 1}
    ranked = sorted(issues, key=lambda i: (SEVERITY_ORDER[i["severity"]], content_first.get(i["metric"], 0), -i["score_gain"]))
    return ranked[:limit]


async def recommend(issues: list[dict], site: str, llm=call_llm, limit: int | None = None, log=lambda m: None) -> dict:
    """Attaches issue['recommendation'] to every issue. Returns a summary of what the AI did."""
    limit = int(os.getenv("AI_MAX_ISSUES", 24)) if limit is None else limit
    by_id = {i["id"]: i for i in issues}
    status = ai_status() if llm is call_llm else {"enabled": True, "provider": "test"}
    chosen = pick_for_ai(issues, limit) if status["enabled"] else []
    results, errors, models = {}, [], set()
    if chosen:
        deadline = time.monotonic() + TIME_BUDGET
        batches = [chosen[i:i + BATCH_SIZE] for i in range(0, len(chosen), BATCH_SIZE)]
        sem = asyncio.Semaphore(3)

        async def run(b):
            async with sem:
                return await _batch(b, site, by_id, llm, deadline, log)

        outcomes = await asyncio.gather(*(run(b) for b in batches))
        failed = []
        for b, (recs, model, errs) in zip(batches, outcomes):
            results.update(recs)
            errors += errs
            if model:
                models.add(model)
            if not recs and not any("API_KEY" in e or "disabled" in e for e in errs):
                failed.append(b)
        # Second pass, one batch at a time: free-tier models are often briefly overloaded (HTTP 503)
        for b in failed:
            if time.monotonic() > deadline - 10:
                break
            await asyncio.sleep(3)
            log(f"Retrying AI batch ({', '.join(i['id'] for i in b)}) after overload")
            recs, model, errs = await _batch(b, site, by_id, llm, deadline, log)
            results.update(recs)
            errors += errs
            if model:
                models.add(model)
    for i in issues:
        if i["id"] in results:
            i["recommendation"] = {"source": "ai", "model": next(iter(models)) if len(models) == 1 else ", ".join(sorted(models)),
                                   **results[i["id"]]}
        else:
            i["recommendation"] = rule_recommendation(i)
    return {"enabled": status["enabled"], "provider": status.get("provider"), "reason": status.get("reason"),
            "requested": len(chosen), "ai_written": len(results), "models": sorted(models),
            "fallback": len(issues) - len(results), "errors": errors[:6]}


async def recommend_one(issue: dict, site: str, llm=call_llm) -> dict:
    """On-demand AI fix for a single issue (button in the issue view)."""
    recs, model, errors = await _batch([issue], site, {issue["id"]: issue}, llm, time.monotonic() + 60, lambda m: None)
    if issue["id"] in recs:
        return {"source": "ai", "model": model, **recs[issue["id"]]}
    rec = rule_recommendation(issue)
    rec["note"] = "AI unavailable: " + ("; ".join(errors) or "no response")
    return rec
