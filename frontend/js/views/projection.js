import { api } from "../api.js";
import { setCrumbs } from "../app.js";
import { headerActions } from "./dashboard.js";
import { $, $$, html, mount, sevBadge, pathOf, fmtNum, METRIC_META, SEVERITIES, plural, toast } from "../ui.js";

const selections = {};   // audit id -> Set of issue ids

export function render(a) {
  setCrumbs([a.site.name, "Score projection"], headerActions(a));
  const fixable = a.issues.filter((i) => i.projectable && i.affects_score);
  const notSim = a.issues.filter((i) => !(i.projectable && i.affects_score));
  const sel = selections[a.id] ||= new Set(fixable.filter((i) => ["critical", "high"].includes(i.severity)).map((i) => i.id));
  const groups = Object.keys(METRIC_META).map((k) => [k, fixable.filter((i) => i.metric === k)]).filter(([, l]) => l.length);
  const view = $("#view");
  mount(view, html`<div class="fade-in">
    <div class="page-head"><div><div class="eyebrow">Projected improvement</div><h1>What if we fix these?</h1>
      <p>Pick fixes and watch the score change. The projection re-runs the <b>same deterministic scoring engine</b> with the selected issues treated as resolved.</p></div>
      <span class="watermark">⚠ Projected score – simulation based on proposed fixes</span></div>
    <div class="proj-top">
      <div class="card"><div class="vs" id="vs"></div></div>
      <div class="card card-pad"><h3 style="font-size:14px">Metric-level change</h3><div id="mbars" class="mt-s"></div>
        <p class="tiny muted mt-s"><span style="color:#6366f1">■</span> current · <span style="color:#22a35a">▨</span> projected gain</p></div>
    </div>
    <div class="grid g2 mt" style="align-items:start">
      <div class="card"><div class="card-head"><h3>Select fixes to simulate</h3>
        <div class="row"><button class="btn sm" data-preset="crit">Critical + high</button><button class="btn sm" data-preset="all">All</button><button class="btn sm ghost" data-preset="none">Clear</button></div></div>
        ${groups.length ? groups.map(([k, list]) => html`<details class="fix-group" open><summary>${METRIC_META[k].icon} ${a.metrics[k].name} <span class="badge neutral">${list.length}</span>
            <span class="tiny muted" style="margin-left:auto">click to collapse</span></summary>
          ${list.map((i) => html`<label class="fix-row"><input type="checkbox" data-id="${i.id}" ${sel.has(i.id) ? "checked" : ""}>
            <span><b>${i.title}</b> <span class="url tiny">${pathOf(i.page_url)}</span></span>${sevBadge(i.severity)}<span class="gain tiny">+${i.score_gain}</span></label>`)}</details>`)
          : html`<div class="empty">No score-affecting issues to simulate.</div>`}
      </div>
      <div class="stack">
        <div class="card card-pad" id="summary"></div>
        <div class="card"><div class="card-head"><h3>Not included in the simulation</h3><span class="sub">${notSim.length}</span></div>
          <div class="card-pad small stack">
            <p class="muted">${a.projection.note}</p>
            ${notSim.slice(0, 8).map((i) => html`<div class="row between"><span>${sevBadge(i.severity)} ${i.title} <span class="url tiny">${pathOf(i.page_url)}</span></span>
              <span class="tiny muted">${i.projectable ? "no score effect" : "needs re-measuring"}</span></div>`)}
            ${notSim.length > 8 ? html`<span class="tiny muted">+${notSim.length - 8} more</span>` : ""}</div></div>
      </div>
    </div></div>`);

  let seq = 0;
  const update = async () => {
    const mine = ++seq;
    let p;
    try { p = await api.project(a.id, [...sel]); } catch (e) { toast(e.message); return; }
    if (mine !== seq) return;
    const d = p.improvement;
    mount($("#vs"), html`<div class="col"><div class="tiny muted">CURRENT (measured)</div><div class="big">${fmtNum(p.current.overall)}</div><div class="small muted">${p.current.band.label}</div></div>
      <div class="arrow">→</div>
      <div class="col"><div class="tiny muted">PROJECTED (simulated)</div><div class="big" style="color:var(--good)">${fmtNum(p.projected.overall)}</div><div class="small muted">${p.projected.band.label}</div>
        <span class="delta ${d ? "" : "zero"}">${d >= 0 ? "+" : ""}${fmtNum(d)} points</span></div>`);
    mount($("#mbars"), Object.entries(p.current.metrics).map(([k, m]) => { const pm = p.projected.metrics[k];
      return html`<div class="mbar"><span>${METRIC_META[k].icon} ${METRIC_META[k].short}</span>
        <div class="tr"><div class="p" style="width:${pm.score ?? 0}%"></div><div class="c" style="width:${m.score ?? 0}%"></div></div>
        <span class="small" style="text-align:right">${fmtNum(m.score)} → <b>${fmtNum(pm.score)}</b></span></div>`; }));
    mount($("#summary"), html`<h3 style="font-size:14px">Simulation summary</h3>
      <div class="grid g3 mt-s"><div class="kpi" style="padding:0"><div class="label">Issues assumed resolved</div><div class="value">${p.resolved_ids.length}</div></div>
        <div class="kpi" style="padding:0"><div class="label">Issues remaining</div><div class="value">${p.remaining}</div></div>
        <div class="kpi" style="padding:0"><div class="label">Score change</div><div class="value" style="color:var(--good)">+${fmtNum(d)}</div></div></div>
      <div class="callout info mt"><span class="ci">ℹ️</span><div class="small">This is <b>not</b> a post-implementation result. After your team ships the fixes,
        <a href="#/new">run a new audit</a> and compare both runs in <a href="#/history">Audit history</a> to see the real change.</div></div>`);
  };
  $$("input[data-id]", view).forEach((c) => c.addEventListener("change", () => { c.checked ? sel.add(c.dataset.id) : sel.delete(c.dataset.id); update(); }));
  $$("[data-preset]", view).forEach((b) => b.addEventListener("click", () => {
    sel.clear();
    if (b.dataset.preset === "all") fixable.forEach((i) => sel.add(i.id));
    if (b.dataset.preset === "crit") fixable.filter((i) => ["critical", "high"].includes(i.severity)).forEach((i) => sel.add(i.id));
    $$("input[data-id]", view).forEach((c) => (c.checked = sel.has(c.dataset.id)));
    update();
  }));
  update();
}
