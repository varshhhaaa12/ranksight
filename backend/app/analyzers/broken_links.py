"""Metric 2 - Broken internal links (mandatory, RSG rule: zero broken links).

A link is BROKEN only when its target answers with a real HTTP 4xx/5xx error, confirmed on
retry for statuses that are often temporary. Timeouts / 429 / 503 after two attempts are
"unverified" and listed separately: they do not prove the page is missing.
"""
from difflib import SequenceMatcher

from ..issues import make_issue
from ..urls import short_path
from .base import AuditContext, plural

PENALTY_PER_BROKEN = 10    # score points lost per unique broken destination


def replacement_candidates(broken: str, good_urls: list[str]) -> list[str]:
    """Crawled pages (verified HTTP 200) whose path looks similar to the broken one.
    The AI may only suggest a replacement from this verified list."""
    bp = short_path(broken).lower()
    scored = sorted(((SequenceMatcher(None, bp, short_path(u).lower()).ratio(), u) for u in good_urls), reverse=True)
    return [u for r, u in scored[:3] if r >= 0.6]


def analyze(ctx: AuditContext):
    checks = ctx.crawl.link_checks
    sources = ctx.crawl.link_sources
    good = [p.final_url for p in ctx.pages if p.status == 200]
    issues, rows = [], []
    counts = {"ok": 0, "redirect": 0, "broken": 0, "unverified": 0}
    for url, c in checks.items():
        counts[c.category] += 1
        if c.category in ("broken", "unverified", "redirect"):
            rows.append({"url": url, "status": c.status, "category": c.category, "final_url": c.final_url,
                         "note": c.note, "found_on": [s["page"] for s in sources.get(url, [])][:10],
                         "found_on_count": len(sources.get(url, []))})
        if c.category != "broken":
            continue
        src = sources.get(url, [])
        first = src[0] if src else {"page": ctx.crawl.start_url, "text": "", "snippet": ""}
        on_pages = sorted({s["page"] for s in src})
        kind = "client error (page not found / gone)" if c.status < 500 else "server error"
        issues.append(make_issue(
            id=ctx.next_id("BL"), metric="broken_links", type="broken_link", page_url=first["page"],
            element=f'<a href="{short_path(url)}">', snippet=first["snippet"] or f'<a href="{url}">',
            measured=str(c.status), expected="HTTP 200 (or a single redirect to a working page)",
            pages=len(on_pages), key_suffix=url,
            evidence=[{"label": "Broken destination", "value": url},
                      {"label": "HTTP status", "value": f"{c.status} — {kind}"},
                      {"label": "Link text", "value": first["text"] or "(no text / image link)"},
                      {"label": "Found on", "value": plural(len(on_pages), "page")},
                      *({"label": "Source page", "value": u} for u in on_pages[:5]),
                      {"label": "Crawler observation", "value": f"Link target requested (HEAD, confirmed with GET) → HTTP {c.status}"}],
            extra={"broken_url": url, "status": c.status, "link_text": first["text"], "source_pages": on_pages[:10],
                   "candidates": replacement_candidates(url, good)}))

    total = len(checks)
    broken = counts["broken"]
    metric = {
        "key": "broken_links",
        "passed": total > 0 and broken == 0,
        "headline": ("No broken internal links found" if broken == 0 else f"{plural(broken, 'broken link')} found") +
                    f" across {total} unique internal links" if total else "No internal links could be checked",
        "values": [
            {"label": "Internal links checked", "value": total},
            {"label": "Working (2xx)", "value": counts["ok"]},
            {"label": "Redirects (3xx → OK)", "value": counts["redirect"]},
            {"label": "Broken (4xx / 5xx)", "value": broken},
            {"label": "Unverified (timeout / 429)", "value": counts["unverified"]},
            {"label": "Not checked (over limit)", "value": ctx.crawl.links_not_checked},
        ],
        "thresholds": ["Pass rule (RSG): zero internal links return HTTP 4xx or 5xx",
                       "Redirects are reported but are not broken links",
                       "Timeouts and HTTP 429/503 are retried; if still failing they are 'unverified', not broken"],
        "method": f"Score = 100 − {PENALTY_PER_BROKEN} points per unique broken destination (minimum 0).",
        "why": "A broken link is a dead end: visitors hit an error page instead of your product, and search engines "
               "waste their visit on pages that do not exist.",
        "limitations": "Links are checked from the audit server; pages behind logins or bot protection may answer differently to real browsers.",
        "pages": rows,
        "facts": {"checked": total},
    }
    return metric, issues


def score(facts: dict, issues: list[dict], resolved: list[dict] = ()) -> float | None:
    if not facts["checked"]:
        return None
    return max(0.0, 100.0 - PENALTY_PER_BROKEN * sum(1 for i in issues if i["type"] == "broken_link"))
