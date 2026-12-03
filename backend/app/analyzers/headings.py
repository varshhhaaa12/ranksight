"""Metric 5 - Heading structure (H1-H6).

Per page we start at 100 points and deduct:
  no H1 -60 · more than one H1 -30 · skipped level (e.g. H2 -> H4) -20 · empty heading(s) -10
Score = average page points.  Pass rule: every page has exactly one H1 and no skipped levels.
"""
from ..issues import make_issue
from .base import AuditContext, plural

DEDUCT = {"h1_missing": 60, "h1_multiple": 30, "heading_skip": 20, "h1_empty": 10}


def find_skips(levels: list[int]) -> list[str]:
    skips = []
    for prev, cur in zip(levels, levels[1:]):
        if cur > prev + 1:
            skips.append(f"H{prev} → H{cur}")
    return skips


def analyze(ctx: AuditContext):
    rows, issues = [], []
    for p in ctx.pages:
        hs = p.data.headings
        h1s = [h for h in hs if h.level == 1]
        levels = [h.level for h in hs]
        skips = find_skips(levels)
        empty = [h for h in hs if not h.text]
        outline = [{"level": h.level, "text": h.text} for h in hs[:40]]
        counts = {f"h{i}": levels.count(i) for i in range(1, 7)}
        found = []
        common = {"outline": outline, "page_title": p.data.title, "counts": counts}

        def add(itype, element, snippet, measured, expected, evidence, **extra):
            found.append(itype)
            issues.append(make_issue(id=ctx.next_id("HS"), metric="headings", type=itype, page_url=p.final_url,
                                     element=element, snippet=snippet, measured=measured, expected=expected,
                                     evidence=evidence, extra={**common, "deduction": DEDUCT[itype], **extra}))

        count_ev = {"label": "Heading counts", "value": " · ".join(f"{k.upper()}: {v}" for k, v in counts.items() if v) or "no headings"}
        if not h1s:
            add("h1_missing", "<h1>", hs[0].snippet if hs else "(page has no heading elements)",
                "0 H1 headings", "Exactly 1 H1", [count_ev, {"label": "First heading", "value": f"H{hs[0].level}: {hs[0].text}" if hs else "none"}])
        elif len(h1s) > 1:
            add("h1_multiple", "<h1>", h1s[1].snippet, plural(len(h1s), "H1 heading"), "Exactly 1 H1",
                [count_ev, *({"label": f"H1 #{n}", "value": h.text or "(empty)"} for n, h in enumerate(h1s[:4], 1))],
                h1_texts=[h.text for h in h1s[:6]])
        if skips:
            add("heading_skip", "heading order", "", ", ".join(dict.fromkeys(skips)), "Levels increase one step at a time (H1 → H2 → H3)",
                [count_ev, {"label": "Skips found", "value": ", ".join(dict.fromkeys(skips))}], skips=skips[:6])
        if empty:
            add("h1_empty", f"<h{empty[0].level}>", empty[0].snippet, plural(len(empty), "heading"),
                "Every heading contains text", [count_ev, {"label": "Empty headings", "value": str(len(empty))}])
        pts = max(0, 100 - sum(DEDUCT[t] for t in found))
        rows.append({"url": p.final_url, **counts, "total": len(hs), "h1_text": h1s[0].text if h1s else None,
                     "skips": list(dict.fromkeys(skips)), "empty": len(empty), "points": pts,
                     "pass": len(h1s) == 1 and not skips, "outline": outline[:25]})
    n = len(rows)
    metric = {
        "key": "headings",
        "passed": n > 0 and all(r["pass"] for r in rows),
        "headline": f"{sum(r['pass'] for r in rows)}/{n} pages have a clean heading structure" if n else "No pages could be analysed",
        "values": [
            {"label": "Pages passing", "value": f"{sum(r['pass'] for r in rows)}/{n}"},
            {"label": "Missing H1", "value": sum(1 for r in rows if r['h1'] == 0)},
            {"label": "Multiple H1", "value": sum(1 for r in rows if r['h1'] > 1)},
            {"label": "Pages with skipped levels", "value": sum(1 for r in rows if r['skips'])},
            {"label": "Empty headings", "value": sum(r['empty'] for r in rows)},
            {"label": "Avg headings / page", "value": round(sum(r['total'] for r in rows) / n, 1) if n else "—"},
        ],
        "thresholds": ["Exactly one H1 per page (the page's main topic)", "No skipped levels (H2 → H4 is a skip)",
                       "No empty headings", "Pass rule: every page has one H1 and no skipped levels"],
        "method": "Each page starts at 100: −60 no H1, −30 multiple H1s, −20 skipped levels, −10 empty headings (min 0). "
                  "Score = average page points.",
        "why": "Headings are the table of contents of a page. A single clear H1 tells search engines and AI assistants what the page "
               "is about; a logical H2/H3 outline makes content easy to scan and to quote.",
        "limitations": "Multiple H1s are valid HTML5 and not penalised hard by Google; we treat one H1 as the best practice for clarity.",
        "pages": rows,
        "facts": {"pages": n},
    }
    return metric, issues


def score(facts: dict, issues: list[dict], resolved: list[dict] = ()) -> float | None:
    n = facts["pages"]
    if not n:
        return None
    per_page: dict[str, int] = {}
    for i in issues:
        per_page[i["page_url"]] = per_page.get(i["page_url"], 0) + i["extra"].get("deduction", 0)
    lost = sum(min(100, d) for d in per_page.values())
    return (100 * n - lost) / n
