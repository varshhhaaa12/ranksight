"""Turns verified issues + recommendations into marketer-facing outputs:
before/after comparisons, expected impact, the prioritised action plan and an executive summary.
Every number here comes from the crawler or the scoring engine, never from the LLM."""
from collections import defaultdict

from . import scoring
from .issues import CATALOG, METRICS
from .rules_fallback import rule_recommendation
from .urls import short_path

SEV_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}
BUCKETS = [
    ("immediately", "Fix immediately", "Critical problems on important pages: they block visitors or crawlers, or remove your search headline."),
    ("this_week", "Fix this week", "High-impact issues that are quick to fix and clearly visible in search results."),
    ("plan", "Plan for improvement", "Quality improvements to schedule into the next content or development sprint."),
]


def _before_content(issue: dict):
    x, t = issue["extra"], issue["type"]
    if t.startswith("title_"):
        return x.get("current_title")
    if t.startswith("meta_"):
        return x.get("current_meta")
    if t in ("heading_skip", "h1_multiple", "h1_missing"):
        return x.get("outline") or []
    if t.startswith("alt_"):
        return [{"src": i["src"], "alt": i.get("alt")} for i in x.get("images", [])]
    if t == "broken_link":
        return x.get("broken_url")
    return None


def comparison(issue: dict) -> dict | None:
    rec = issue.get("recommendation") or {}
    prop = rec.get("proposed")
    if not prop:
        return None
    kind = prop["kind"]
    after = prop["value"]
    if kind == "h1":   # show the outline with the new H1 on top
        kind, after = "headings", [{"level": 1, "text": prop["value"]}] + (issue["extra"].get("outline") or [])
    if kind == "alt":
        before_map = {i["src"]: i.get("alt") for i in issue["extra"].get("images", [])}
        after = [{"src": a["src"], "before": before_map.get(a["src"]), "alt": a["alt"]} for a in prop["value"]]
    m = METRICS[issue["metric"]]
    gain = issue.get("score_gain", 0)
    return {
        "issue_id": issue["id"], "kind": kind, "metric": issue["metric"], "page_url": issue["page_url"],
        # headings outlines are re-levelled by code; everything else proposed by the AI is labelled as AI-generated
        "ai_generated": rec.get("source") == "ai" and kind != "headings",
        "computed": kind == "headings" or rec.get("source") != "ai",
        "before": {"content": _before_content(issue), "measured": issue["measured"], "why_fails": issue["root_cause"]["verified"]},
        "after": {"content": after, "why_better": rec.get("why") or rec.get("solution"), "check": rec.get("check"),
                  "expected": (f"Resolves this {m} issue → overall score +{gain:g} pts (simulated)" if gain
                               else f"Resolves this {m} finding (no direct score change)")},
        "note": prop.get("note") or "Suggestion only — nothing has been changed on the website.",
    }


def impact(issue: dict) -> dict:
    rec = issue.get("recommendation") or {}
    gain = issue.get("score_gain", 0)
    if not issue["projectable"]:
        tech = "Not simulated: the new response time can only be known by re-measuring after the change."
    elif not issue["affects_score"]:
        tech = "Quality improvement; does not change the score under the current scoring rules."
    else:
        tech = f"Measured value moves from “{issue['measured']}” to the target ({issue['expected']}). Overall score +{gain:g} pts in simulation."
    return {
        "current": f"{issue['title']} on {short_path(issue['page_url'])}: {issue['measured']}.",
        "proposed": rec.get("solution", ""),
        "technical": tech,
        "seo": rec.get("benefit_seo") or issue["impact"]["seo"],
        "ux": rec.get("benefit_ux") or issue["impact"]["ux"],
        "assumptions": rec.get("assumptions") or "Assumes the fix is implemented as described and the page is otherwise unchanged.",
        "disclaimer": "Potential benefit, not a guarantee: rankings, traffic and conversions depend on many factors outside this audit.",
    }


def action_plan(metrics: dict, issues: list[dict]) -> dict:
    groups = defaultdict(list)
    for i in issues:
        groups[i["type"]].append(i)
    base = scoring.compute(metrics, issues)["overall"]
    actions = []
    for t, items in groups.items():
        items.sort(key=lambda i: SEV_RANK[i["severity"]])
        top = items[0]
        sev = top["severity"]
        ids = {i["id"] for i in items if i["projectable"] and i["affects_score"]}
        gain = scoring.gain_if_resolved(metrics, issues, ids, base) if ids else 0.0
        pages = sorted({i["page_url"] for i in items})
        n = len(items)
        # one issue -> its own (possibly AI) fix; several pages -> the generic fix that applies to all of them
        rec = (top.get("recommendation") or {}) if n == 1 else rule_recommendation(top)
        title = CATALOG[t]["title"]
        actions.append({
            "id": f"A-{t}", "type": t, "title": title + (f" ({n} {'pages' if t != 'broken_link' else 'links'})" if n > 1 else ""),
            "metric": top["metric"], "metric_name": METRICS[top["metric"]], "severity": sev,
            "severity_counts": {s: sum(1 for i in items if i["severity"] == s) for s in SEV_RANK if any(i["severity"] == s for i in items)},
            "pages": pages[:12], "pages_count": len(pages), "issue_ids": [i["id"] for i in items],
            "why": CATALOG[t]["seo"], "solution": rec.get("solution", ""),
            "steps": rec.get("steps", [])[:4],
            "evidence": f"{top['measured']} on {short_path(top['page_url'])}" + (f" and {n - 1} more" if n > 1 else "") +
                        f" (expected: {top['expected']})",
            "expected_gain": gain,
            "impact": ((f"+{gain:g} overall points if all {n} are fixed (simulated)" if n > 1 else f"+{gain:g} overall points when fixed (simulated)") if gain else
                       "Not simulated in the score (re-measure after the change)" if not top["projectable"] else "Quality improvement (no score change)"),
        })
    actions.sort(key=lambda a: (SEV_RANK[a["severity"]], -a["expected_gain"], -a["pages_count"]))
    bucket_of = lambda a: "immediately" if a["severity"] == "critical" else "this_week" if a["severity"] == "high" else "plan"
    out = []
    order = 1
    for key, label, desc in BUCKETS:
        items = [a for a in actions if bucket_of(a) == key]
        for a in items:
            a["order"] = order
            order += 1
        out.append({"key": key, "label": label, "description": desc, "actions": items})
    return {"buckets": out, "total_actions": len(actions)}


def executive_summary(site: str, score: dict, counts: dict, crawl: dict, metrics: dict, plan: dict, projected: dict) -> str:
    band = score["band"]["label"].lower()
    worst = score["reducers"][0]["name"] if score["reducers"] else None
    first = next((b["actions"][0] for b in plan["buckets"] if b["actions"]), None)
    parts = [
        f"{site} scored {score['overall']:g}/100 ({band}) across {crawl['analysed']} analysed pages.",
        f"The audit found {sum(counts.values())} issues: {counts.get('critical', 0)} critical, {counts.get('high', 0)} high, "
        f"{counts.get('medium', 0)} medium and {counts.get('low', 0)} low.",
    ]
    passed = [m["name"] for k, m in score["metrics"].items() if metrics[k].get("passed")]
    if passed:
        parts.append(f"Passing: {', '.join(passed)}.")
    if worst:
        parts.append(f"The biggest drag on the score is {worst}.")
    if first:
        parts.append(f"Start with “{first['title']}”.")
    if projected["improvement"] > 0:
        parts.append(f"Fixing every simulated issue could raise the score to about {projected['projected']['overall']:g}/100 "
                     f"(+{projected['improvement']:g}) — a projection, not a measured result.")
    return " ".join(parts)
