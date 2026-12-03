"""Deterministic SEO scoring engine.

Overall score (0-100) = sum over the five metrics of  metric_score (0-100) × weight / 100.

Weights are NOT equal: the metrics that hurt a business most carry more points.
  Titles & meta descriptions  25  RSG-mandatory; it is the text people see and click in Google
  Broken internal links       25  RSG-mandatory; a dead link stops a visitor completely
  Page load performance       20  slow pages lose visitors, but the page still works
  Heading structure           15  helps search engines understand the topic
  Image alt text              15  accessibility + image search; least direct effect on traffic
The weights must add up to 100. Change WEIGHTS to re-balance; nothing else needs editing.

The SAME function produces the actual score and the projected score: for a projection we simply
pass the ids of issues that are assumed fixed. The LLM is never involved in any number here.

Missing data is never rewarded: if a metric could not be measured (e.g. no pages crawled), it
contributes 0 points and the result is flagged as incomplete.
"""
from .analyzers import alt_text, broken_links, headings, performance, title_meta
from .issues import METRICS

WEIGHTS = {"title_meta": 25, "broken_links": 25, "performance": 20, "headings": 15, "alt_text": 15}
WEIGHT_REASONS = {
    "title_meta": "RSG-mandatory; the headline and text people see and click in search results",
    "broken_links": "RSG-mandatory; a dead link stops a visitor and a crawler completely",
    "performance": "slow pages lose visitors, but the content still works",
    "headings": "helps search engines and AI assistants understand the page topic",
    "alt_text": "accessibility and image search; the least direct effect on traffic",
}
assert sum(WEIGHTS.values()) == 100, "scoring weights must add up to 100"
SCORERS = {"title_meta": title_meta.score, "broken_links": broken_links.score, "performance": performance.score,
           "alt_text": alt_text.score, "headings": headings.score}


def overall_band(score: float) -> dict:
    if score >= 90:
        return {"label": "Excellent", "tone": "good", "summary": "The site is in very good SEO health; only fine-tuning remains."}
    if score >= 75:
        return {"label": "Good", "tone": "good", "summary": "Solid foundations with a few issues worth fixing."}
    if score >= 50:
        return {"label": "Needs improvement", "tone": "warn", "summary": "Several issues are holding the site back in search."}
    return {"label": "Poor", "tone": "bad", "summary": "Serious SEO problems need attention before anything else."}


def metric_status(score: float | None) -> str:
    if score is None:
        return "unavailable"
    return "good" if score >= 85 else "needs_work" if score >= 60 else "poor"


def compute(metrics: dict[str, dict], issues: list[dict], resolved_ids: set[str] = frozenset()) -> dict:
    per = {}
    total = 0.0
    complete = True
    for key, weight in WEIGHTS.items():
        m = metrics[key]
        mine = [i for i in issues if i["metric"] == key and i["affects_score"]]
        active = [i for i in mine if i["id"] not in resolved_ids]
        resolved = [i for i in mine if i["id"] in resolved_ids]
        s = SCORERS[key](m["facts"], active, resolved)
        if s is None:
            complete = False
        s = None if s is None else round(max(0.0, min(100.0, s)), 1)
        contribution = 0.0 if s is None else round(s * weight / 100, 2)
        total += contribution
        per[key] = {"name": METRICS[key], "score": s, "weight": weight, "weight_reason": WEIGHT_REASONS[key], "contribution": contribution,
                    "lost": round(weight - contribution, 2), "status": metric_status(s), "issues": len(active)}
    overall = round(total, 1)
    reducers = sorted(({"metric": k, "name": v["name"], "lost": v["lost"]} for k, v in per.items() if v["lost"] > 0.05),
                      key=lambda r: -r["lost"])
    return {"overall": overall, "band": overall_band(overall), "metrics": per, "complete": complete,
            "reducers": reducers, "weights": dict(WEIGHTS),
            "formula": "Σ metric score × weight / 100 (weights: " + ", ".join(f"{METRICS[k]} {w}" for k, w in WEIGHTS.items()) + ")"}


def gain_if_resolved(metrics: dict, issues: list[dict], ids: set[str], baseline: float | None = None) -> float:
    base = compute(metrics, issues)["overall"] if baseline is None else baseline
    return round(compute(metrics, issues, ids)["overall"] - base, 2)


def annotate_gains(metrics: dict, issues: list[dict]) -> None:
    """Store on every issue how many overall points fixing it alone would regain."""
    base = compute(metrics, issues)["overall"]
    for i in issues:
        i["score_gain"] = gain_if_resolved(metrics, issues, {i["id"]}, base) if (i["projectable"] and i["affects_score"]) else 0.0


def project(metrics: dict, issues: list[dict], resolved_ids: set[str]) -> dict:
    """Projected score - a simulation of the selected fixes, using the same engine."""
    valid = {i["id"] for i in issues if i["projectable"] and i["affects_score"]}
    chosen = set(resolved_ids) & valid
    current = compute(metrics, issues)
    projected = compute(metrics, issues, chosen)
    return {
        "label": "Projected score – simulation based on proposed fixes",
        "current": current, "projected": projected,
        "improvement": round(projected["overall"] - current["overall"], 1),
        "resolved_ids": sorted(chosen),
        "ignored_ids": sorted(set(resolved_ids) - chosen),
        "remaining": len([i for i in issues if i["id"] not in chosen]),
        "note": "Performance issues are not simulated: we cannot know the response time after a server change. "
                "Re-run the audit after deploying fixes to get the real score.",
    }
