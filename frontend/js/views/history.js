import { api } from "../api.js";
import { setCrumbs } from "../app.js";
import { $, $$, html, mount, fmtDate, fmtNum, sevBadge, pathOf, errorState, METRIC_META, toast } from "../ui.js";

export async function render() {
  setCrumbs(["Audits", "History"]);
  const view = $("#view");
  mount(view, html`<div class="skeleton" style="height:300px"></div>`);
  let audits;
  try { ({ audits } = await api.history()); } catch (e) { mount(view, errorState(e)); return; }
  const picked = new Set();
  mount(view, html`<div class="fade-in">
    <div class="page-head"><div><div class="eyebrow">Audit history</div><h1>Previous audits</h1>
      <p>Open any earlier report, or tick two audits of the same website to compare them and see what improved or regressed.</p></div>
      <button class="btn primary" id="cmp" disabled>Compare selected (0/2)</button></div>
    <div class="card">${audits.length ? html`<table class="tbl"><thead><tr><th></th><th>Website</th><th>Date</th><th class="num">Pages</th><th class="num">Issues</th><th class="num">Score</th><th>Status</th><th></th></tr></thead><tbody>
      ${audits.map((a) => html`<tr><td>${a.status === "completed" ? html`<input type="checkbox" data-pick="${a.id}" data-domain="${a.domain}" style="accent-color:var(--brand)">` : ""}</td>
        <td><b>${a.site_name}</b><div class="tiny muted">${a.url}</div></td><td class="small">${fmtDate(a.created_at)}</td>
        <td class="num">${a.pages ?? "—"}</td><td class="num">${a.issues ?? "—"}</td>
        <td class="num"><b>${a.score == null ? "—" : fmtNum(a.score)}</b></td>
        <td>${a.status === "completed" ? html`<span class="badge pass">Completed</span>` : html`<span class="badge fail">Failed</span>`}</td>
        <td>${a.status === "completed" ? html`<a class="btn sm" href="#/a/${a.id}">Open →</a>` : ""}</td></tr>`)}</tbody></table>`
      : html`<div class="empty"><div class="big">🕘</div>No audits yet. <a href="#/new">Run the first one →</a></div>`}</div></div>`);
  const btn = $("#cmp");
  $$("[data-pick]", view).forEach((c) => c.addEventListener("change", () => {
    if (c.checked) {
      const first = [...picked][0];
      const dom = first && $(`[data-pick="${first}"]`, view).dataset.domain;
      if (dom && dom !== c.dataset.domain) { c.checked = false; toast("Pick two audits of the same website"); return; }
      if (picked.size >= 2) { c.checked = false; toast("Only two audits can be compared"); return; }
      picked.add(c.dataset.pick);
    } else picked.delete(c.dataset.pick);
    btn.disabled = picked.size !== 2; btn.textContent = `Compare selected (${picked.size}/2)`;
  }));
  btn.addEventListener("click", () => { const [x, y] = [...picked]; location.hash = `#/compare/${x}/${y}`; });
}

export async function renderCompare(a, b) {
  setCrumbs(["Audits", "History", "Compare"]);
  const view = $("#view");
  let c;
  try { c = await api.compare(a, b); } catch (e) { mount(view, errorState(e, "#/history", "Back to history")); return; }
  const d = c.score_change;
  const col = (x, label) => html`<div class="card card-pad" style="text-align:center"><div class="tiny muted">${label}</div><div style="font-size:44px;font-weight:800">${fmtNum(x.score)}</div>
    <div class="small muted">${fmtDate(x.date)} · ${x.pages} pages</div><a class="btn sm mt-s" href="#/a/${x.id}">Open report</a></div>`;
  const list = (items, empty) => items.length ? items.map((i) => html`<div class="issue-line" style="cursor:default">${sevBadge(i.severity)}<div><div class="il-title">${i.title}</div><div class="il-sub url">${pathOf(i.page_url)}</div></div><span class="tiny muted">${METRIC_META[i.metric].icon}</span></div>`)
    : html`<div class="empty small">${empty}</div>`;
  mount(view, html`<div class="fade-in">
    <div class="page-head"><div><div class="eyebrow">Audit comparison</div><h1>What changed between the two audits</h1><p>${c.note}</p></div></div>
    <div class="cmp-head">${col(c.older, "EARLIER AUDIT")}<div style="text-align:center"><div style="font-size:30px;font-weight:800;color:${d > 0 ? "var(--good)" : d < 0 ? "var(--bad)" : "var(--muted)"}">${d > 0 ? "+" : ""}${fmtNum(d)}</div><div class="tiny muted">points</div></div>${col(c.newer, "LATEST AUDIT")}</div>
    <div class="card mt"><table class="tbl"><thead><tr><th>Metric</th><th class="num">Earlier</th><th class="num">Latest</th><th class="num">Change</th></tr></thead><tbody>
      ${c.metrics.map((m) => { const ch = (m.newer ?? 0) - (m.older ?? 0); return html`<tr><td>${METRIC_META[m.key].icon} ${m.name}</td><td class="num">${fmtNum(m.older)}</td><td class="num">${fmtNum(m.newer)}</td>
        <td class="num" style="color:${ch > 0 ? "var(--good)" : ch < 0 ? "var(--bad)" : "inherit"}">${ch > 0 ? "+" : ""}${fmtNum(ch)}</td></tr>`; })}</tbody></table></div>
    <div class="grid g2 mt">
      <div class="card"><div class="card-head"><h3>✓ Resolved since earlier audit</h3><span class="badge pass">${c.resolved.length}</span></div>${list(c.resolved, "No resolved issues.")}</div>
      <div class="card"><div class="card-head"><h3>✕ Newly detected</h3><span class="badge fail">${c.new.length}</span></div>${list(c.new, "No new issues.")}</div>
    </div><p class="small muted mt-s">${c.persisting} issues are present in both audits.</p></div>`);
}
