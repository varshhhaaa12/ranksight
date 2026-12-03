import { setCrumbs } from "../app.js";
import { headerActions } from "./dashboard.js";
import { $, $$, html, mount, animate, bar, passBadge, statusBadge, sevBadge, pathOf, fmtNum, METRIC_META, plural, statusCode } from "../ui.js";

const KEYS = ["title_meta", "broken_links", "performance", "alt_text", "headings"];

export function render(a, key) {
  const m = a.metrics[key], sc = a.score.metrics[key];
  if (!m) { location.hash = `#/a/${a.id}`; return; }
  setCrumbs([a.site.name, "Metrics", m.name], headerActions(a));
  const issues = a.issues.filter((i) => i.metric === key);
  const view = $("#view");
  mount(view, html`<div class="fade-in">
    <div class="tabs">${KEYS.map((k) => html`<button data-k="${k}" class="${k === key ? "active" : ""}">${METRIC_META[k].icon} ${METRIC_META[k].short}
      <span class="tiny" style="color:${a.score.metrics[k].status === "good" ? "var(--good)" : a.score.metrics[k].status === "poor" ? "var(--bad)" : "var(--warn)"}">${a.score.metrics[k].score == null ? "—" : Math.round(a.score.metrics[k].score)}</span></button>`)}</div>
    <div class="page-head"><div><div class="eyebrow">Metric ${KEYS.indexOf(key) + 1} of 5</div><h1>${METRIC_META[key].icon} ${m.name}</h1><p>${m.headline}</p></div>
      <div class="row">${passBadge(m.passed)} ${statusBadge(sc.status)}
        <div class="card" style="padding:8px 16px;text-align:center"><div style="font-size:26px;font-weight:800">${sc.score == null ? "—" : fmtNum(sc.score)}</div><div class="tiny muted">score /100 → ${fmtNum(sc.contribution)}/${sc.weight} pts</div></div></div></div>

    <div class="values-grid">${m.values.map((v) => html`<div class="card kpi"><div class="label">${v.label}</div><div class="value">${v.value}</div></div>`)}</div>

    <div class="grid g3 mt">
      <div class="card card-pad"><h3 style="font-size:14px">Why it matters</h3><p class="small mt-s" style="color:var(--ink-2)">${m.why}</p></div>
      <div class="card card-pad"><h3 style="font-size:14px">Thresholds & pass rule</h3><ul class="rule-list small mt-s">${m.thresholds.map((t) => html`<li>${t}</li>`)}</ul></div>
      <div class="card card-pad"><h3 style="font-size:14px">How the score is calculated</h3><p class="small mt-s" style="color:var(--ink-2)">${m.method}</p>
        ${sc.weight_reason ? html`<p class="small mt-s"><b>Weight: ${sc.weight} of 100 points</b> — ${sc.weight_reason}.</p>` : ""}
        <p class="tiny muted mt-s"><b>Limitations:</b> ${m.limitations}</p></div>
    </div>

    ${chart(key, m)}
    <div class="card mt"><div class="card-head"><h3>Page-level findings</h3><span class="sub">${plural(m.pages.length, key === "broken_links" ? "flagged link" : "page")}</span></div>
      <div class="table-wrap">${table(key, m, a)}</div></div>

    <div class="card mt"><div class="card-head"><h3>Issues from this metric</h3><span class="sub">${plural(issues.length, "issue")}</span></div>
      ${issues.length ? issues.map((i) => html`<div class="issue-line" data-issue="${i.id}">${sevBadge(i.severity)}
        <div style="min-width:0"><div class="il-title">${i.title}</div><div class="il-sub url">${pathOf(i.page_url)} · ${i.measured}</div></div>
        <span class="small muted">${i.id} →</span></div>`) : html`<div class="empty">✓ No issues for this metric.</div>`}</div>
  </div>`);
  animate(view);
  $$("[data-k]", view).forEach((b) => b.addEventListener("click", () => (location.hash = `#/a/${a.id}/metric/${b.dataset.k}`)));
  $$("[data-issue]", view).forEach((el) => el.addEventListener("click", () => (location.hash = `#/a/${a.id}/issues/${el.dataset.issue}`)));
  $$("[data-outline]", view).forEach((b) => b.addEventListener("click", () => {
    const row = m.pages[+b.dataset.outline];
    const box = $(`#outline-${b.dataset.outline}`);
    box.hidden = !box.hidden;
    if (!box.hidden) mount(box, outline(row.outline));
  }));
}

export function outline(items, mark = "bad") {
  let prev = 0;
  return html`<div class="outline">${items.length ? items.map((h) => {
    const bad = (prev && h.level > prev + 1) || false; prev = h.level;
    return html`<div class="h" style="padding-left:${(h.level - 1) * 16}px"><span class="lvl ${bad ? mark : ""}">H${h.level}</span><span>${h.text || html`<i class="faint">(empty)</i>`}</span></div>`;
  }) : html`<i class="faint">No headings on this page</i>`}</div>`;
}

function chart(key, m) {
  if (key === "title_meta" && m.pages.length) {
    const strip = (field, lo, hi, max, label) => html`<div><div class="row between small"><b>${label}</b><span class="muted">green zone = ${lo}–${hi} characters</span></div>
      <div class="len-strip"><div class="axis"></div><div class="ok-zone" style="left:${(lo / max) * 100}%;width:${((hi - lo) / max) * 100}%"></div>
      ${m.pages.map((p) => { const v = p[field] ?? 0; const ok = v >= lo && v <= hi;
        return html`<span class="dot" title="${pathOf(p.url)}: ${p[field] ?? "missing"}" style="left:${Math.min(100, (v / max) * 100)}%;background:${p[field] == null ? "#94a3b8" : ok ? "#22a35a" : "#e0453a"}"></span>`; })}
      ${[0, lo, hi, max].map((t) => html`<span class="tick" style="left:${(t / max) * 100}%">${t}</span>`)}</div></div>`;
    return html`<div class="card card-pad mt"><h3 style="font-size:14px;margin-bottom:10px">Length distribution — every page is a dot</h3>
      ${strip("title_len", 30, 60, 100, "Title length")}${strip("meta_len", 70, 160, 220, "Meta description length")}</div>`;
  }
  if (key === "performance" && m.chart?.length) {
    const max = Math.max(2500, ...m.chart.map((c) => c.total));
    return html`<div class="grid ${m.pagespeed ? "g2" : ""} mt"><div class="card card-pad"><div class="row between"><h3 style="font-size:14px">Slowest pages</h3>
      <span class="tiny muted"><span style="color:#6366f1">■</span> TTFB · <span style="color:#a5b4fc">■</span> full HTML · <span style="color:var(--bad)">|</span> 800 ms TTFB guidance</span></div>
      <div class="hbars mt">${m.chart.map((c) => html`<div class="hbar"><span class="url" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis" title="${c.url}">${pathOf(c.url)}</span>
        <div class="track"><span class="total" style="width:${(c.total / max) * 100}%"></span><span class="ttfb" style="width:${(c.ttfb / max) * 100}%"></span><span class="threshold" style="left:${(800 / max) * 100}%"></span></div>
        <span class="tiny" style="text-align:right">${Math.round(c.ttfb)} / ${Math.round(c.total)} ms</span></div>`)}</div></div>
      ${m.pagespeed ? html`<div class="card card-pad"><h3 style="font-size:14px">Google PageSpeed Insights — home page (mobile)</h3>
        <div style="font-size:40px;font-weight:800;margin-top:8px">${m.pagespeed.performance_score}<span class="small muted">/100 Lighthouse</span></div>
        <table class="tbl mt-s">${Object.entries(m.pagespeed.lab).map(([k, v]) => html`<tr><td>${k} (lab)</td><td class="num">${v || "—"}</td></tr>`)}
        ${m.pagespeed.field ? Object.entries(m.pagespeed.field).map(([k, v]) => html`<tr><td>${k} (real users)</td><td class="num">${v ?? "—"}</td></tr>`) : ""}</table>
        <p class="tiny muted mt-s">Shown for context only; not part of the score (only available for one page).</p></div>`
      : html``}</div>
      <div class="callout info mt-s"><span class="ci">ℹ️</span><div>These are server response times measured once from the audit server. They are <b>not</b> a Core Web Vitals assessment (no rendering, images or real-user devices).</div></div>`;
  }
  if (key === "alt_text" && m.pages.some((p) => p.content)) {
    const rows = m.pages.filter((p) => p.content).sort((x, y) => x.coverage - y.coverage).slice(0, 14);
    return html`<div class="card card-pad mt"><h3 style="font-size:14px">Alt-text coverage by page (lowest first)</h3><div class="hbars mt">
      ${rows.map((p) => html`<div class="hbar"><span class="url" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${pathOf(p.url)}</span>
        ${bar(p.coverage, p.coverage >= 95 ? "good" : p.coverage >= 80 ? "needs_work" : "poor")}<span class="tiny" style="text-align:right">${p.coverage}% · ${p.with_alt}/${p.content}</span></div>`)}</div></div>`;
  }
  return "";
}

function table(key, m, a) {
  const P = m.pages;
  if (!P.length) return html`<div class="empty">${key === "broken_links" ? "✓ No broken, redirected or unverified internal links." : "No rows."}</div>`;
  const pill = (state, txt) => html`<span class="state-pill ${state}">${txt}</span>`;
  if (key === "title_meta") return html`<table class="tbl"><thead><tr><th>Page</th><th>Title</th><th class="num">Len</th><th>Meta description</th><th class="num">Len</th><th>Result</th></tr></thead><tbody>
    ${P.map((p) => html`<tr><td class="url" style="max-width:180px">${pathOf(p.url)}</td>
      <td style="max-width:260px"><div class="clip">${p.title || html`<i class="faint">missing</i>`}</div>${p.title_duplicate ? pill("dup", "duplicate") : ""}</td>
      <td class="num">${pill(p.title_state === "ok" ? "ok" : p.title_state, p.title_len ?? "—")}</td>
      <td style="max-width:320px"><div class="clip small">${p.meta || html`<i class="faint">missing</i>`}</div>${p.meta_duplicate ? pill("dup", "duplicate") : ""}</td>
      <td class="num">${pill(p.meta_state === "ok" ? "ok" : p.meta_state, p.meta_len ?? "—")}</td><td>${passBadge(p.pass)}</td></tr>`)}</tbody></table>`;
  if (key === "broken_links") return html`<table class="tbl"><thead><tr><th>Status</th><th>Link destination</th><th>Verdict</th><th>Found on</th></tr></thead><tbody>
    ${P.map((p) => html`<tr><td>${statusCode(p.status, p.status == null)}</td><td class="url" style="max-width:340px">${pathOf(p.url)}${p.category === "redirect" ? html`<div class="tiny muted">→ ${pathOf(p.final_url)}</div>` : ""}</td>
      <td>${p.category === "broken" ? html`<span class="badge fail">Broken</span>` : p.category === "redirect" ? html`<span class="badge low">Redirect</span>` : html`<span class="badge warn">Unverified</span>`}
        ${p.note ? html`<div class="tiny muted">${p.note}</div>` : ""}</td>
      <td class="small">${p.found_on.slice(0, 2).map((u) => html`<div class="url">${pathOf(u)}</div>`)}${p.found_on_count > 2 ? html`<span class="tiny muted">+${p.found_on_count - 2} more</span>` : ""}</td></tr>`)}</tbody></table>`;
  if (key === "performance") return html`<table class="tbl"><thead><tr><th>Page</th><th class="num">TTFB</th><th class="num">HTML response</th><th class="num">Size</th><th>Rating</th></tr></thead><tbody>
    ${P.map((p) => { const r = (x) => pill(x === "good" ? "ok" : x === "poor" ? "bad" : "short", x.replace("_", " "));
      return html`<tr><td class="url">${pathOf(p.url)}</td><td class="num">${Math.round(p.ttfb_ms)} ms ${r(p.ttfb_rating)}</td><td class="num">${Math.round(p.total_ms)} ms ${r(p.total_rating)}</td><td class="num">${p.size_kb} KB</td><td class="num">${p.points}</td></tr>`; })}</tbody></table>`;
  if (key === "alt_text") return html`<table class="tbl"><thead><tr><th>Page</th><th class="num">Images</th><th class="num">Content</th><th class="num">Decorative</th><th class="num">With alt</th><th class="num">Missing</th><th class="num">Coverage</th></tr></thead><tbody>
    ${P.map((p) => html`<tr><td class="url">${pathOf(p.url)}</td><td class="num">${p.images}</td><td class="num">${p.content}</td><td class="num">${p.decorative}</td><td class="num">${p.with_alt}</td>
      <td class="num">${p.missing ? html`<b style="color:var(--bad)">${p.missing}</b>` : 0}</td><td class="num">${p.coverage == null ? "n/a" : p.coverage + "%"}</td></tr>`)}</tbody></table>`;
  return html`<table class="tbl"><thead><tr><th>Page</th><th>H1 text</th><th class="num">H1</th><th class="num">H2</th><th class="num">H3</th><th class="num">H4–6</th><th>Problems</th><th class="num">Points</th><th></th></tr></thead><tbody>
    ${P.map((p, n) => html`<tr><td class="url" style="max-width:170px">${pathOf(p.url)}</td><td style="max-width:220px"><div class="clip small">${p.h1_text || html`<i class="faint">none</i>`}</div></td>
      <td class="num">${p.h1 === 1 ? p.h1 : html`<b style="color:var(--bad)">${p.h1}</b>`}</td><td class="num">${p.h2}</td><td class="num">${p.h3}</td><td class="num">${p.h4 + p.h5 + p.h6}</td>
      <td class="small">${p.skips.length ? html`<div>Skips: ${p.skips.join(", ")}</div>` : ""}${p.empty ? html`<div>${p.empty} empty</div>` : ""}${p.pass ? passBadge(true) : ""}</td>
      <td class="num">${p.points}</td><td><button class="btn sm ghost" data-outline="${n}">Outline</button></td></tr>
      <tr><td colspan="9" id="outline-${n}" hidden style="background:var(--surface-2)"></td></tr>`)}</tbody></table>`;
}
