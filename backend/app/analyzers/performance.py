"""Metric 3 - Page load performance (server response).

What we measure: for every crawled HTML page, the time to first byte (TTFB) and the total time
to download the HTML. This is the SERVER side of speed only. It is NOT a Core Web Vitals
assessment: it does not include images, scripts, rendering or real-user devices. When
ENABLE_PAGESPEED=true we also show Google PageSpeed Insights lab data for the home page
(reported separately, not used in the score, because it is not available for every page).
"""
from statistics import mean, median

from ..issues import make_issue
from .base import AuditContext

TTFB_GOOD, TTFB_POOR = 800, 1800          # ms - Google's published TTFB guidance (good <= 0.8s, poor > 1.8s)
TOTAL_GOOD, TOTAL_POOR = 1000, 2500       # ms - full HTML download (our own threshold)
POINTS = {"good": 100, "needs_improvement": 50, "poor": 0}


def rate(value: float | None, good: float, poor: float) -> str | None:
    if value is None:
        return None
    return "good" if value <= good else "needs_improvement" if value <= poor else "poor"


def page_points(row: dict) -> float:
    return (POINTS[row["ttfb_rating"]] + POINTS[row["total_rating"]]) / 2


def analyze(ctx: AuditContext):
    rows, issues = [], []
    for p in ctx.pages:
        if p.ttfb_ms is None or p.total_ms is None:
            continue
        r = {"url": p.final_url, "ttfb_ms": p.ttfb_ms, "total_ms": p.total_ms, "size_kb": round(p.size_bytes / 1024, 1),
             "ttfb_rating": rate(p.ttfb_ms, TTFB_GOOD, TTFB_POOR), "total_rating": rate(p.total_ms, TOTAL_GOOD, TOTAL_POOR)}
        r["points"] = page_points(r)
        rows.append(r)
        if r["points"] == 100:
            continue
        worst_ttfb = POINTS[r["ttfb_rating"]] <= POINTS[r["total_rating"]]
        itype = "slow_ttfb" if worst_ttfb else "slow_response"
        val = p.ttfb_ms if worst_ttfb else p.total_ms
        good, poor = (TTFB_GOOD, TTFB_POOR) if worst_ttfb else (TOTAL_GOOD, TOTAL_POOR)
        rating = r["ttfb_rating"] if worst_ttfb else r["total_rating"]
        issues.append(make_issue(
            id=ctx.next_id("PF"), metric="performance", type=itype, page_url=p.final_url,
            element="HTML document response", snippet=f"GET {p.final_url} → HTTP {p.status}",
            measured=f"{val:,.0f} ms", expected=f"≤ {good:,} ms (poor above {poor:,} ms)",
            projectable=False,
            evidence=[{"label": "Time to first byte", "value": f"{p.ttfb_ms:,.0f} ms ({r['ttfb_rating'].replace('_', ' ')})"},
                      {"label": "Total HTML response", "value": f"{p.total_ms:,.0f} ms ({r['total_rating'].replace('_', ' ')})"},
                      {"label": "HTML size", "value": f"{r['size_kb']} KB"},
                      {"label": "Rating", "value": rating.replace("_", " ")},
                      {"label": "Measurement", "value": "One request from the audit server; not real-user data"}],
            extra={"ttfb_ms": p.ttfb_ms, "total_ms": p.total_ms, "size_kb": r["size_kb"], "rating": rating}))
    rows.sort(key=lambda r: r["total_ms"], reverse=True)
    ttfbs = [r["ttfb_ms"] for r in rows]
    totals = [r["total_ms"] for r in rows]
    n = len(rows)
    poor = sum(1 for r in rows if "poor" in (r["ttfb_rating"], r["total_rating"]))
    metric = {
        "key": "performance",
        "passed": n > 0 and poor == 0 and mean(ttfbs) <= TTFB_GOOD,
        "headline": (f"Average TTFB {mean(ttfbs):,.0f} ms · {n - len(issues)}/{n} pages fast" if n else "No response times measured"),
        "values": [
            {"label": "Average TTFB", "value": f"{mean(ttfbs):,.0f} ms" if n else "—"},
            {"label": "Median TTFB", "value": f"{median(ttfbs):,.0f} ms" if n else "—"},
            {"label": "Average HTML response", "value": f"{mean(totals):,.0f} ms" if n else "—"},
            {"label": "Slowest page", "value": f"{rows[0]['total_ms']:,.0f} ms" if n else "—"},
            {"label": "Pages over threshold", "value": len(issues)},
            {"label": "Pages rated poor", "value": poor},
        ],
        "thresholds": [f"TTFB: good ≤ {TTFB_GOOD} ms, needs improvement ≤ {TTFB_POOR} ms, poor above (Google's TTFB guidance)",
                       f"HTML response: good ≤ {TOTAL_GOOD} ms, needs improvement ≤ {TOTAL_POOR} ms, poor above",
                       f"Pass rule: no page rated poor and average TTFB ≤ {TTFB_GOOD} ms"],
        "method": "Each page earns 100 (good), 50 (needs improvement) or 0 (poor) for TTFB and for HTML response time; "
                  "page points = the average of the two. Score = average over all measured pages.",
        "why": "Speed is the first impression. Slow pages lose visitors before they see your offer, and server response "
               "time is the foundation every other loading step waits for.",
        "limitations": "Single measurement per page from the audit server, made while crawling politely. It reflects the server and "
                       "network, not images, JavaScript or real-user devices. This is NOT a Core Web Vitals assessment.",
        "pages": rows,
        "chart": [{"url": r["url"], "ttfb": r["ttfb_ms"], "total": r["total_ms"]} for r in rows[:15]],
        "pagespeed": None,
        "facts": {"points": [r["points"] for r in rows]},
    }
    return metric, issues


def score(facts: dict, issues: list[dict], resolved: list[dict] = ()) -> float | None:
    pts = facts["points"]
    return mean(pts) if pts else None
