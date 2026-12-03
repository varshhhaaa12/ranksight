"""Deterministic severity classification.

Severity = base level for the problem type, then adjusted by business relevance:
  * KEY PAGE (home page, pricing/product/signup-type pages, or pages linked from most of the site)
    -> one level higher for problems visible in search results or blocking visitors.
  * SITE-WIDE (the same problem on many pages, or a broken link on many pages) -> one level higher.
  * Problems that do not affect the score (e.g. file-name alt text) are capped at LOW.
Every issue gets a plain-English reason explaining exactly which rules applied.
"""
from urllib.parse import urlsplit

LEVELS = ["low", "medium", "high", "critical"]
KEY_WORDS = ("pricing", "price", "plans", "product", "features", "signup", "sign-up", "register", "demo",
             "contact", "download", "enterprise", "solutions", "buy", "shop", "get-started", "trial")

BASE = {
    "title_missing": "high", "title_duplicate": "medium", "title_short": "medium", "title_long": "low",
    "meta_missing": "medium", "meta_duplicate": "medium", "meta_short": "low", "meta_long": "low",
    "broken_link": "high",
    "slow_ttfb": "medium", "slow_response": "medium",
    "alt_missing": "medium", "alt_poor": "low",
    "h1_missing": "medium", "h1_multiple": "low", "heading_skip": "low", "h1_empty": "low",
}
# Highest level each type can reach after adjustments (a short title is never an emergency).
CAP = {"title_missing": "critical", "broken_link": "critical", "h1_missing": "high", "alt_missing": "high",
       "slow_ttfb": "high", "slow_response": "high", "heading_skip": "medium", "h1_multiple": "medium", "h1_empty": "low"}
# Types whose severity rises on key pages (visible in search results or blocking visitors)
KEY_PAGE_SENSITIVE = {"title_missing", "title_short", "title_duplicate", "meta_missing", "broken_link",
                      "slow_ttfb", "slow_response", "h1_missing", "alt_missing"}

REASON = {
    "title_missing": "a missing title removes the page's headline in search results",
    "title_duplicate": "duplicate titles make pages compete with each other",
    "title_short": "a short title under-uses the most important ranking text",
    "title_long": "a long title is only cut off, the page still has a headline",
    "meta_missing": "without a description you lose control of the search snippet",
    "meta_duplicate": "duplicate descriptions are often ignored by search engines",
    "meta_short": "a short description is a minor optimisation",
    "meta_long": "an over-long description is only truncated",
    "broken_link": "visitors and crawlers reach an error page",
    "slow_ttfb": "slow server responses delay everything else on the page",
    "slow_response": "slow HTML delivery delays the whole page",
    "alt_missing": "content images are invisible to screen readers and image search",
    "alt_poor": "the alt text exists but is not descriptive (no score impact)",
    "h1_missing": "the page has no clear main topic heading",
    "h1_multiple": "several H1s dilute the main topic but content is still structured",
    "heading_skip": "skipped levels are a structural clean-up item",
    "h1_empty": "empty headings are a minor clean-up item",
}


def bump(level: str, steps: int = 1) -> str:
    return LEVELS[min(len(LEVELS) - 1, LEVELS.index(level) + steps)]


def key_pages(pages: list, link_sources: dict[str, list[dict]]) -> dict[str, str]:
    """Returns {url: why it is important} for business-critical pages: the home page and pages whose
    URL shows a conversion purpose (pricing, product, signup...). Being in the main navigation is NOT
    enough - on most sites the crawler reaches nearly every page through the nav."""
    out = {}
    for p in pages:
        path = urlsplit(p.final_url).path.lower()
        if p.depth == 0 or path in ("", "/"):
            out[p.final_url] = "home page"
        elif any(w in path for w in KEY_WORDS):
            out[p.final_url] = "conversion page (" + next(w for w in KEY_WORDS if w in path) + ")"
    return out


def classify(issues: list, important: dict[str, str], total_pages: int) -> None:
    """Sets issue.severity and issue.severity_reason in place."""
    by_type: dict[str, int] = {}
    for i in issues:
        by_type[i.type] = by_type.get(i.type, 0) + 1
    for i in issues:
        level = BASE[i.type]
        reasons = [f"Base level {level.upper()}: {REASON[i.type]}."]
        if not i.affects_score:
            i.severity, i.severity_reason = "low", reasons[0]
            continue
        why_key = important.get(i.page_url)
        if i.type == "broken_link":
            src_keys = [important[s] for s in i.extra.get("source_pages", []) if s in important]
            if src_keys:
                why_key = src_keys[0]
            if i.extra.get("status", 0) >= 500:
                reasons.append("Server error (5xx) on our own site.")
        if why_key and i.type in KEY_PAGE_SENSITIVE:
            level = bump(level)
            reasons.append(f"Raised one level: affects a key page ({why_key}).")
        sitewide = (i.pages_affected >= 5) or (total_pages >= 5 and by_type[i.type] >= 0.5 * total_pages and i.type != "heading_skip")
        if sitewide and level != "critical":
            level = bump(level)
            reasons.append("Raised one level: the problem is site-wide "
                           f"({i.pages_affected if i.pages_affected >= 5 else by_type[i.type]} pages).")
        cap = CAP.get(i.type, "high")
        if LEVELS.index(level) > LEVELS.index(cap):
            level = cap
            reasons.append(f"Capped at {cap.upper()} (the maximum for this problem type).")
        i.severity = level
        i.severity_reason = " ".join(reasons) + f" Final: {level.upper()}."
