"""Render a saved audit (from the SQLite history) as Markdown for RESULTS.md.

Usage:  .venv/bin/python -m scripts.results_md <audit_id> > results_body.md
Every number comes straight from the stored audit JSON - nothing is typed in by hand.
"""
import sys

from backend.app import database
from backend.app.urls import short_path


def cell(s) -> str:
    return str(s if s is not None else "—").replace("|", "\\|").replace("\n", " ")


def render(r: dict) -> str:
    out = []
    w = out.append
    s = r["score"]
    w(f"## Audit summary (audit `{r['id']}`, {r['started_at']} UTC)\n")
    w(f"> {r['summary']}\n")
    w("| | |\n|---|---|")
    for k, v in [("URL audited", r["site"]["final_url"]), ("Pages discovered", r["crawl"]["discovered"]),
                 ("Pages crawled & analysed", r["crawl"]["analysed"]), ("Crawl errors", r["crawl"]["failed"]),
                 ("Crawl limits", f"{r['settings']['max_pages']} pages, depth {r['settings']['max_depth']}"),
                 ("Audit duration", f"{r['duration_s']} s"), ("Issues", len(r["issues"])),
                 ("Severity", " · ".join(f"{n} {k}" for k, n in r["severity_counts"].items()))]:
        w(f"| {k} | {cell(v)} |")
    w(f"\n## Overall SEO score: **{s['overall']:g} / 100 — {s['band']['label']}**\n")
    w("| Metric | Score /100 | Weight | Points | Pass rule | Result |\n|---|---|---|---|---|---|")
    for k, m in s["metrics"].items():
        md = r["metrics"][k]
        w(f"| {m['name']} | {cell(m['score'])} | {m['weight']} | {m['contribution']:g} / {m['weight']} | {'Pass' if md['passed'] else 'Fail'} | {cell(md['headline'])} |")
    w(f"\nFormula: {s['formula']}.\n")
    w("## The five metrics in detail\n")
    for k, m in r["metrics"].items():
        w(f"### {m['name']}\n")
        w(" · ".join(f"**{v['label']}:** {v['value']}" for v in m["values"]) + "\n")
        w(f"*Thresholds:* {'; '.join(m['thresholds'])}.  \n*Scoring:* {m['method']}\n")
        if k == "title_meta":
            fails = [p for p in m["pages"] if not p["pass"]]
            w("| Page | Title (len) | Meta description (len) |\n|---|---|---|")
            for p in fails:
                t = f"{cell(p['title'])} ({p['title_len']}){' — duplicate' if p['title_duplicate'] else ''}"
                d = f"{cell((p['meta'] or '')[:90])}{'…' if p['meta'] and len(p['meta']) > 90 else ''} ({p['meta_len']}){' — duplicate' if p['meta_duplicate'] else ''}"
                w(f"| `{short_path(p['url'])}` | {t} | {d} |")
            w(f"\n{len(m['pages']) - len(fails)} other pages pass both rules.\n")
        elif k == "broken_links":
            rows = [p for p in m["pages"] if p["category"] == "broken"]
            w("| Broken link | HTTP | Found on |\n|---|---|---|")
            for p in rows:
                w(f"| `{short_path(p['url'])}` | {p['status']} | {', '.join('`' + short_path(u) + '`' for u in p['found_on'][:3])} |")
            w("")
        elif k == "performance":
            w("| Slowest pages | TTFB | HTML response |\n|---|---|---|")
            for p in m["pages"][:8]:
                w(f"| `{short_path(p['url'])}` | {p['ttfb_ms']:.0f} ms ({p['ttfb_rating'].replace('_', ' ')}) | {p['total_ms']:.0f} ms |")
            w("")
        elif k == "headings":
            bad = [p for p in m["pages"] if not p["pass"] or p["empty"]]
            w("| Page | H1 count | Skips | Empty |\n|---|---|---|---|")
            for p in bad:
                w(f"| `{short_path(p['url'])}` | {p['h1']} | {', '.join(p['skips']) or '—'} | {p['empty']} |")
            w("")
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    w("## Detected issues (sorted by severity)\n")
    w("| ID | Severity | Problem | Page | Measured | Expected |\n|---|---|---|---|---|---|")
    for i in sorted(r["issues"], key=lambda i: order[i["severity"]]):
        w(f"| {i['id']} | {i['severity']} | {i['title']} | `{short_path(i['page_url'])}` | {cell(i['measured'])} | {cell(i['expected'])} |")
    w("\n## AI recommendations (examples, with before → after)\n")
    w(f"AI: {r['ai']['ai_written']} issues got AI-written fixes ({', '.join(r['ai']['models']) or 'none'}); "
      f"{r['ai']['fallback']} used rule-based fixes. Proposals are checked by code (✓ = passes the rule).\n")
    ai = [i for i in r["issues"] if i["recommendation"]["source"] == "ai" and i["recommendation"].get("proposed")]
    for i in ai[:8]:
        rec, x = i["recommendation"], i["extra"]
        before = x.get("current_title") if i["type"].startswith("title") else x.get("current_meta") if i["type"].startswith("meta") else ""
        chk = rec.get("check") or {}
        w(f"**{i['id']} — {i['title']}** on `{short_path(i['page_url'])}` ({i['severity']})  ")
        w(f"Before: “{cell(before)}” ({i['measured']})  ")
        w(f"After (AI proposal): “{cell(rec['proposed']['value'])}” — {'✓' if chk.get('passed') else '✗'} {chk.get('detail', '')}  ")
        w(f"Why: {cell(rec['why'])}\n")
    w("## Final prioritised action plan\n")
    for b in r["action_plan"]["buckets"]:
        w(f"### {b['label']}\n")
        for a in b["actions"]:
            w(f"{a['order']}. **{a['title']}** ({a['severity']}, {a['metric_name']}) — {a['solution']} *Impact: {a['impact']}.*")
        w("")
    p = r["projection"]
    w(f"## Current vs projected score\n\nCurrent (measured): **{p['current']['overall']:g}** → projected if every simulated fix is applied: "
      f"**{p['projected']['overall']:g}** (+{p['improvement']:g}). *{p['label']}.* {p['note']}\n")
    return "\n".join(out)


if __name__ == "__main__":
    report = database.load(sys.argv[1])
    if not report:
        sys.exit(f"No completed audit {sys.argv[1]}")
    print(render(report))
