"""Metric 1 - Title tag & meta description (mandatory, RSG rule: title 30-60, meta 70-160 chars)."""
from collections import defaultdict

from ..issues import make_issue
from ..urls import short_path
from .base import AuditContext, plural

TITLE_MIN, TITLE_MAX = 30, 60
META_MIN, META_MAX = 70, 160


def _status(length: int | None, lo: int, hi: int) -> str:
    if length is None:
        return "missing"
    return "short" if length < lo else "long" if length > hi else "ok"


def analyze(ctx: AuditContext):
    rows, issues = [], []
    by_title, by_meta = defaultdict(list), defaultdict(list)
    for p in ctx.pages:
        d = p.data
        if d.title:
            by_title[d.title.lower()].append(p.final_url)
        if d.meta_description:
            by_meta[d.meta_description.lower()].append(p.final_url)

    for p in ctx.pages:
        d, url = p.data, p.final_url
        t_len = len(d.title) if d.title else None
        m_len = len(d.meta_description) if d.meta_description else None
        t_state, m_state = _status(t_len, TITLE_MIN, TITLE_MAX), _status(m_len, META_MIN, META_MAX)
        t_dupes = [u for u in by_title.get((d.title or "").lower(), []) if u != url] if d.title else []
        m_dupes = [u for u in by_meta.get((d.meta_description or "").lower(), []) if u != url] if d.meta_description else []
        title_pass = t_state == "ok" and not t_dupes
        meta_pass = m_state == "ok" and not m_dupes
        rows.append({"url": url, "title": d.title, "title_len": t_len, "title_state": t_state,
                     "title_duplicate": bool(t_dupes), "meta": d.meta_description, "meta_len": m_len,
                     "meta_state": m_state, "meta_duplicate": bool(m_dupes),
                     "title_pass": title_pass, "meta_pass": meta_pass, "pass": title_pass and meta_pass})
        base_extra = {"current_title": d.title, "current_meta": d.meta_description,
                      "h1": next((h.text for h in d.headings if h.level == 1), None), "path": short_path(url)}

        if t_state != "ok":
            measured = "no <title> tag" if t_len is None else f"{t_len} characters"
            issues.append(make_issue(
                id=ctx.next_id("TM"), metric="title_meta", type=f"title_{t_state}", page_url=url,
                element="<title>", snippet=d.title_snippet or "(no <title> element in <head>)",
                measured=measured, expected=f"{TITLE_MIN}–{TITLE_MAX} characters, unique per page",
                evidence=[{"label": "Title found", "value": d.title or "— none —"},
                          {"label": "Length", "value": "—" if t_len is None else f"{t_len} chars"},
                          {"label": "Rule (RSG)", "value": f"{TITLE_MIN}–{TITLE_MAX} characters"},
                          {"label": "<title> tags in HTML", "value": str(d.title_count)}],
                extra=base_extra))
        if t_dupes:
            issues.append(make_issue(
                id=ctx.next_id("TM"), metric="title_meta", type="title_duplicate", page_url=url,
                element="<title>", snippet=d.title_snippet, measured=f"shared with {plural(len(t_dupes), 'other page')}",
                expected="A unique title on every page", pages=len(t_dupes) + 1,
                evidence=[{"label": "Duplicated title", "value": d.title},
                          *({"label": "Also used on", "value": u} for u in t_dupes[:5])],
                extra={**base_extra, "duplicates": t_dupes[:5]}))
        if m_state != "ok":
            measured = "no meta description" if m_len is None else f"{m_len} characters"
            issues.append(make_issue(
                id=ctx.next_id("TM"), metric="title_meta", type=f"meta_{m_state}", page_url=url,
                element='<meta name="description">',
                snippet=d.meta_snippet or '(no <meta name="description"> in <head>)',
                measured=measured, expected=f"{META_MIN}–{META_MAX} characters, unique per page",
                evidence=[{"label": "Description found", "value": d.meta_description or "— none —"},
                          {"label": "Length", "value": "—" if m_len is None else f"{m_len} chars"},
                          {"label": "Rule (RSG)", "value": f"{META_MIN}–{META_MAX} characters"}],
                extra=base_extra))
        if m_dupes:
            issues.append(make_issue(
                id=ctx.next_id("TM"), metric="title_meta", type="meta_duplicate", page_url=url,
                element='<meta name="description">', snippet=d.meta_snippet,
                measured=f"shared with {plural(len(m_dupes), 'other page')}", expected="A unique description on every page",
                pages=len(m_dupes) + 1,
                evidence=[{"label": "Duplicated description", "value": d.meta_description},
                          *({"label": "Also used on", "value": u} for u in m_dupes[:5])],
                extra={**base_extra, "duplicates": m_dupes[:5]}))

    n = len(rows)
    t_ok = sum(r["title_pass"] for r in rows)
    m_ok = sum(r["meta_pass"] for r in rows)
    metric = {
        "key": "title_meta",
        "passed": n > 0 and t_ok == n and m_ok == n,
        "headline": (f"{t_ok}/{n} titles and {m_ok}/{n} meta descriptions pass" if n else "No pages could be analysed"),
        "values": [
            {"label": "Titles passing", "value": f"{t_ok}/{n}"},
            {"label": "Meta descriptions passing", "value": f"{m_ok}/{n}"},
            {"label": "Missing titles", "value": sum(r["title_state"] == "missing" for r in rows)},
            {"label": "Missing descriptions", "value": sum(r["meta_state"] == "missing" for r in rows)},
            {"label": "Duplicate titles", "value": sum(r["title_duplicate"] for r in rows)},
            {"label": "Duplicate descriptions", "value": sum(r["meta_duplicate"] for r in rows)},
        ],
        "thresholds": [f"Title: present, {TITLE_MIN}–{TITLE_MAX} characters, not shared with another page",
                       f"Meta description: present, {META_MIN}–{META_MAX} characters, not shared with another page",
                       "Pass rule (RSG): every crawled page meets both rules"],
        "method": "Score = (pages with a passing title + pages with a passing description) ÷ (2 × pages analysed) × 100.",
        "why": "The title is the blue headline in Google results and the meta description is usually the text under it. "
               "Together they are your free advert in search: they decide whether someone clicks.",
        "limitations": "Search engines sometimes rewrite titles/snippets themselves; character counts are a proxy for the pixel width actually displayed.",
        "pages": rows,
        "facts": {"pages": n},
    }
    return metric, issues


def score(facts: dict, issues: list[dict], resolved: list[dict] = ()) -> float | None:
    n = facts["pages"]
    if not n:
        return None
    bad_t = {i["page_url"] for i in issues if i["type"].startswith("title_")}
    bad_m = {i["page_url"] for i in issues if i["type"].startswith("meta_")}
    return 100 * ((n - len(bad_t)) + (n - len(bad_m))) / (2 * n)
