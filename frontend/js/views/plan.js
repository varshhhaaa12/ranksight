import { setCrumbs } from "../app.js";
import { headerActions } from "./dashboard.js";
import { $, $$, html, mount, sevBadge, pathOf, plural, METRIC_META } from "../ui.js";

export function actionCard(a, x, compact = false) {
  return html`<div class="card action">
    <div class="a-top"><span class="order">${x.order}</span><div style="flex:1"><h4>${x.title}</h4>
      <div class="a-meta">${sevBadge(x.severity)}<span class="badge neutral">${METRIC_META[x.metric].icon} ${x.metric_name}</span><span class="badge neutral">${plural(x.pages_count, "page")}</span></div></div></div>
    <div class="a-row"><b>Why fix it:</b> ${x.why}</div>
    <div class="a-row"><b>Solution:</b> ${x.solution}</div>
    ${!compact && x.steps.length ? html`<ol class="small" style="margin:6px 0 0;padding-left:18px;color:var(--ink-2)">${x.steps.map((s) => html`<li>${s}</li>`)}</ol>` : ""}
    <div class="a-row"><b>Evidence:</b> ${x.evidence}</div>
    <div class="a-row"><b>Expected impact:</b> <span class="${x.expected_gain ? "gain" : ""}">${x.impact}</span></div>
    ${!compact ? html`<div class="a-row"><b>Affected pages:</b> ${x.pages.slice(0, 4).map((p) => html`<span class="url tiny" style="display:block">${pathOf(p)}</span>`)}${x.pages_count > 4 ? html`<span class="tiny muted">+${x.pages_count - 4} more</span>` : ""}</div>
      <div class="row mt-s"><a class="btn sm" href="#/a/${a.id}/issues/${x.issue_ids[0]}">Open evidence & fix →</a></div>` : ""}
  </div>`;
}

export function render(a) {
  setCrumbs([a.site.name, "Action plan"], headerActions(a));
  const view = $("#view");
  const total = a.action_plan.total_actions;
  mount(view, html`<div class="fade-in">
    <div class="page-head"><div><div class="eyebrow">Final prioritised action plan</div><h1>What your team should do, in order</h1>
      <p>${total} actions built from the verified findings, grouped by urgency and ordered by severity and simulated score gain. Similar issues are merged into one action.</p></div>
      <div class="row"><button class="btn" id="copy">⧉ Copy as checklist</button><a class="btn primary" href="#/a/${a.id}/report">▤ Full report</a></div></div>
    <div class="plan-cols">${a.action_plan.buckets.map((b) => html`<div class="plan-col">
      <div class="plan-col-head ${b.key}"><h3>${b.label} · ${b.actions.length}</h3><p>${b.description}</p></div>
      <div class="body">${b.actions.length ? b.actions.map((x) => actionCard(a, x)) : html`<div class="empty small">Nothing here 🎉</div>`}</div></div>`)}</div>
  </div>`);
  $("#copy").addEventListener("click", async () => {
    const lines = [`SEO action plan — ${a.site.name} (${a.site.final_url})`, `Score ${a.score.overall}/100`, ""];
    a.action_plan.buckets.forEach((b) => { lines.push(`## ${b.label}`); b.actions.forEach((x) => lines.push(`[ ] ${x.order}. ${x.title} — ${x.solution} (${x.severity}; ${x.impact})`)); lines.push(""); });
    try { await navigator.clipboard.writeText(lines.join("\n")); const { toast } = await import("../ui.js"); toast("Checklist copied to clipboard"); } catch { alert(lines.join("\n")); }
  });
}
