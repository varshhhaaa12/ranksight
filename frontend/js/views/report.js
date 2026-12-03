// Full report in the 13-section order required by the brief. "Export PDF" uses the browser's
// print-to-PDF with a print stylesheet (no extra server dependency).
import { setCrumbs } from "../app.js";
import { beforeAfter } from "./issues.js";
import { actionCard } from "./plan.js";
import { $, html, mount, animate, sevBadge, passBadge, statusBadge, sourceBadge, pathOf, fmtDate, fmtNum, METRIC_META, SEVERITIES, cap, plural, bar } from "../ui.js";

const SECTIONS = ["Website Overview", "Overall SEO Score", "SEO Metric Performance Summary", "Detailed Five-Metric Analysis", "Identified Problems",
  "Root Cause Explanations", "Severity Classification", "Supporting Evidence", "AI-Generated Solutions", "Before-and-After Comparisons",
  "Expected Impact Analysis", "Current Versus Projected SEO Score", "Final Prioritised Action Plan"];
const ORDER = { critical: 0, high: 1, medium: 2, low: 3 };

export function render(a) {
  setCrumbs([a.site.name, "Full report"], html`<button class="btn sm" id="json">⬇ JSON</button><button class="btn sm primary" id="pdf">⬇ Export PDF</button>`);
  const issues = [...a.issues].sort((x, y) => ORDER[x.severity] - ORDER[y.severity]);
  const sec = (n, body) => html`<section class="r-section" id="s${n}"><h2><span class="no">${String(n).padStart(2, "0")}</span>${SECTIONS[n - 1]}</h2>${body}</section>`;
  const p = a.projection;
  const view = $("#view");
  mount(view, html`<div class="report fade-in">
    <div class="report-cover"><div><div class="eyebrow" style="color:#a5b4fc">SEO audit report · RankSight</div><h1>${a.site.name}</h1>
      <p style="color:#b9c2dc;margin-top:6px">${a.site.final_url}<br>${fmtDate(a.started_at)} · ${a.crawl.analysed} pages analysed</p></div>
      <div class="cover-score"><b>${fmtNum(a.score.overall)}</b><span style="color:#b9c2dc">/100 · ${a.score.band.label}</span></div></div>
    <div class="card mt no-print"><ol class="toc">${SECTIONS.map((s, n) => html`<li><a href="javascript:void(0)" data-jump="s${n + 1}">${s}</a></li>`)}</ol></div>

    ${sec(1, html`<div class="card card-pad"><p>${a.summary}</p><table class="tbl mt">
      ${[["Website", a.site.name], ["URL audited", a.site.final_url], ["Audit date", fmtDate(a.started_at)], ["Pages discovered", a.crawl.discovered],
         ["Pages successfully crawled & analysed", a.crawl.analysed], ["Crawl errors", a.crawl.failed], ["Total issues", a.issues.length],
         ["Crawl limits", `${a.settings.max_pages} pages, depth ${a.settings.max_depth}, ${a.settings.concurrency} parallel requests`], ["robots.txt", a.crawl.robots_found ? "found and respected" : "not found"]]
        .map(([k, v]) => html`<tr><td class="muted" style="width:260px">${k}</td><td><b>${v}</b></td></tr>`)}</table></div>`)}

    ${sec(2, html`<div class="card card-pad"><div class="row wrap" style="gap:28px"><div style="font-size:56px;font-weight:800;line-height:1">${fmtNum(a.score.overall)}<span class="small muted">/100</span></div>
      <div><div class="band ${a.score.band.tone}" style="margin:0">${a.score.band.label}</div><p class="small muted">${a.score.band.summary}</p>
      <p class="small mt-s">Formula: ${a.score.formula}. Main factors reducing the score: ${a.score.reducers.slice(0, 3).map((r) => `${r.name} (−${fmtNum(r.lost)})`).join(", ") || "none"}.</p></div></div></div>`)}

    ${sec(3, html`<div class="card"><table class="tbl"><thead><tr><th>Metric</th><th>Result</th><th class="num">Score</th><th class="num">Weight</th><th class="num">Points</th><th>Status</th><th>Rule</th></tr></thead><tbody>
      ${Object.entries(a.score.metrics).map(([k, m]) => html`<tr><td><b>${METRIC_META[k].icon} ${m.name}</b></td><td class="small">${a.metrics[k].headline}</td>
        <td class="num">${fmtNum(m.score)}</td><td class="num">${m.weight}</td><td class="num">${fmtNum(m.contribution)}/${m.weight}</td><td>${statusBadge(m.status)}</td><td>${passBadge(a.metrics[k].passed)}</td></tr>`)}</tbody></table></div>`)}

    ${sec(4, Object.entries(a.metrics).map(([k, m]) => html`<div class="card card-pad r-block mt-s"><div class="row between"><h3 style="font-size:15px">${METRIC_META[k].icon} ${m.name}</h3>${passBadge(m.passed)}</div>
      <p class="small muted mt-s">${m.why}</p>
      <div class="row wrap mt-s">${m.values.map((v) => html`<span class="badge neutral">${v.label}: <b>${v.value}</b></span>`)}</div>
      <p class="small mt-s"><b>Thresholds:</b> ${m.thresholds.join(" · ")}</p><p class="small mt-s"><b>Scoring:</b> ${m.method}</p>
      <p class="tiny muted mt-s"><b>Limitations:</b> ${m.limitations}</p></div>`))}

    ${sec(5, html`<div class="card"><table class="tbl"><thead><tr><th>ID</th><th>Problem</th><th>Page</th><th>Measured</th><th>Expected</th><th>Severity</th></tr></thead><tbody>
      ${issues.map((i) => html`<tr><td class="mono">${i.id}</td><td>${i.title}</td><td class="url">${pathOf(i.page_url)}</td><td class="small">${i.measured}</td><td class="small">${i.expected}</td><td>${sevBadge(i.severity)}</td></tr>`)}
      </tbody></table>${issues.length ? "" : html`<div class="empty">No problems detected.</div>`}</div>`)}

    ${sec(6, groupByType(issues).map(([t, list]) => html`<div class="card card-pad r-block mt-s"><h3 style="font-size:14px">${list[0].title} <span class="badge neutral">${list.length}</span></h3>
      <p class="small mt-s"><span class="badge verified">✓ Verified</span> ${list[0].root_cause.verified}</p>
      <p class="small mt-s"><span class="badge neutral">? Possible</span> ${list[0].root_cause.possible.join("; ")}</p>
      <p class="small mt-s muted"><b>SEO impact:</b> ${list[0].impact.seo} <b>UX impact:</b> ${list[0].impact.ux}</p></div>`))}

    ${sec(7, html`<div class="card card-pad"><div class="row wrap">${SEVERITIES.map((s) => html`<span class="badge ${s}" style="font-size:13px;padding:4px 12px">${cap(s)}: ${a.severity_counts[s] || 0}</span>`)}</div>
      <p class="small mt">Severity starts from a fixed level per problem type, is raised one level on key pages (home or conversion pages) and for site-wide problems, and is capped per type. Rules are deterministic — the AI does not set severity.</p>
      <table class="tbl mt-s">${issues.slice(0, 25).map((i) => html`<tr><td class="mono">${i.id}</td><td>${sevBadge(i.severity)}</td><td class="small">${i.severity_reason}</td></tr>`)}</table></div>`)}

    ${sec(8, issues.slice(0, 20).map((i) => html`<div class="card card-pad r-block mt-s"><div class="row between"><b>${i.id} · ${i.title}</b><span class="url tiny">${pathOf(i.page_url)}</span></div>
      <table class="tbl mt-s">${i.evidence.slice(0, 6).map((e) => html`<tr><td class="muted" style="width:200px">${e.label}</td><td class="small">${e.value}</td></tr>`)}</table>
      ${i.snippet ? html`<pre class="code mt-s">${i.snippet}</pre>` : ""}</div>`))}
    ${issues.length > 20 ? html`<p class="small muted mt-s">+${issues.length - 20} more issues — full evidence for each is in the JSON export and the Issues view.</p>` : ""}

    ${sec(9, issues.map((i) => { const r = i.recommendation || {}; return html`<div class="card card-pad r-block mt-s"><div class="row between wrap"><b>${i.id} · ${i.title}</b>${sourceBadge(r)}</div>
      <p class="mt-s"><b>${r.solution}</b></p>${r.why ? html`<p class="small muted mt-s">${r.why}</p>` : ""}
      <ol class="small" style="margin:8px 0 0;padding-left:18px">${(r.steps || []).map((s) => html`<li>${s}</li>`)}</ol></div>`; }))}

    ${sec(10, a.comparisons.length ? a.comparisons.map((c) => html`<div class="r-block mt"><div class="small strong" style="margin-bottom:6px">${c.issue_id} · ${pathOf(c.page_url)}</div>${beforeAfter(c, a)}</div>`)
      : html`<p class="muted">No content-level corrections were generated.</p>`)}

    ${sec(11, html`<div class="card"><table class="tbl"><thead><tr><th>Issue</th><th>Technical improvement</th><th>Potential SEO benefit</th><th>Potential UX benefit</th></tr></thead><tbody>
      ${issues.slice(0, 30).map((i) => html`<tr class="r-block"><td class="small"><b>${i.id}</b><br>${i.title}</td><td class="small">${i.impact_analysis.technical}</td><td class="small">${i.impact_analysis.seo}</td><td class="small">${i.impact_analysis.ux}</td></tr>`)}</tbody></table>
      <p class="tiny muted" style="padding:12px 14px">⚠ Potential benefits, not guarantees: rankings, traffic and conversions depend on many factors outside this audit.</p></div>`)}

    ${sec(12, html`<div class="card card-pad"><span class="watermark">⚠ ${p.label}</span>
      <div class="row wrap mt" style="gap:30px"><div><div class="tiny muted">CURRENT (measured)</div><div style="font-size:40px;font-weight:800">${fmtNum(p.current.overall)}</div></div>
        <div style="font-size:26px;color:var(--faint)">→</div><div><div class="tiny muted">PROJECTED (all simulated fixes)</div><div style="font-size:40px;font-weight:800;color:var(--good)">${fmtNum(p.projected.overall)}</div></div>
        <span class="badge pass" style="font-size:14px">+${fmtNum(p.improvement)} points</span></div>
      <table class="tbl mt">${Object.entries(p.current.metrics).map(([k, m]) => html`<tr><td>${m.name}</td><td class="num">${fmtNum(m.score)}</td><td class="num">→ <b>${fmtNum(p.projected.metrics[k].score)}</b></td></tr>`)}</table>
      <p class="small mt-s">Issues assumed resolved: <b>${p.resolved_ids.length}</b> · remaining: <b>${p.remaining}</b>. ${p.note}</p></div>`)}

    ${sec(13, a.action_plan.buckets.map((b) => html`<h3 style="font-size:15px;margin:18px 0 10px">${b.label} <span class="muted small">— ${b.description}</span></h3>
      ${b.actions.length ? html`<div class="grid g2">${b.actions.map((x) => actionCard(a, x, true))}</div>` : html`<p class="muted small">Nothing in this group.</p>`}`))}

    <p class="tiny muted mt-l" style="text-align:center">Generated by RankSight · audit ${a.id} · scores and measurements computed by code; AI-written text is labelled.</p>
  </div>`);
  animate(view);
  view.querySelectorAll("[data-jump]").forEach((l) => l.addEventListener("click", () => document.getElementById(l.dataset.jump).scrollIntoView({ behavior: "smooth" })));
  $("#pdf").addEventListener("click", () => window.print());
  $("#json").addEventListener("click", () => {
    const blob = new Blob([JSON.stringify(a, null, 2)], { type: "application/json" });
    const link = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: `ranksight-${a.site.domain}-${a.id}.json` });
    link.click(); URL.revokeObjectURL(link.href);
  });
}

function groupByType(issues) {
  const m = new Map();
  issues.forEach((i) => { if (!m.has(i.type)) m.set(i.type, []); m.get(i.type).push(i); });
  return [...m.entries()];
}
