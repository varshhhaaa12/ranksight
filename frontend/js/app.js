// Router + shared state. Each view is a module exporting render(ctx).
import { api } from "./api.js";
import { $, html, mount, errorState, skeleton } from "./ui.js";
import * as landing from "./views/landing.js";
import * as pipelineView from "./views/pipeline.js";
import * as dashboard from "./views/dashboard.js";
import * as metric from "./views/metric.js";
import * as issues from "./views/issues.js";
import * as projection from "./views/projection.js";
import * as plan from "./views/plan.js";
import * as report from "./views/report.js";
import * as history from "./views/history.js";

export const state = { audit: null, runningId: localStorage.getItem("rs.running") || null };

export async function loadAudit(id, force = false) {
  if (!force && state.audit?.id === id) return state.audit;
  state.audit = await api.report(id);
  localStorage.setItem("rs.last", id);
  return state.audit;
}
export function setAudit(a) { state.audit = a; }

const routes = [
  [/^#\/new$/, () => landing.render()],
  [/^#\/run\/(\w+)$/, (id) => pipelineView.render(id)],
  [/^#\/a\/(\w+)$/, (id) => withAudit(id, dashboard.render)],
  [/^#\/a\/(\w+)\/metric\/(\w+)$/, (id, k) => withAudit(id, (a) => metric.render(a, k))],
  [/^#\/a\/(\w+)\/issues(?:\/([\w-]+))?$/, (id, iid) => withAudit(id, (a) => issues.render(a, iid))],
  [/^#\/a\/(\w+)\/projection$/, (id) => withAudit(id, projection.render)],
  [/^#\/a\/(\w+)\/plan$/, (id) => withAudit(id, plan.render)],
  [/^#\/a\/(\w+)\/report$/, (id) => withAudit(id, report.render)],
  [/^#\/history$/, () => history.render()],
  [/^#\/compare\/(\w+)\/(\w+)$/, (a, b) => history.renderCompare(a, b)],
];

async function withAudit(id, fn) {
  const view = $("#view");
  if (state.audit?.id !== id) mount(view, skeleton());
  try {
    const a = await loadAudit(id);
    renderNav();
    await fn(a);
  } catch (e) {
    if (e.code === "in_progress") { location.hash = `#/run/${id}`; return; }
    mount(view, errorState(e));
  }
}

export function setCrumbs(parts, actions = "") {
  mount($("#crumbs"), parts.map((p, i) => html`${i ? html`<span class="sep">/</span>` : ""}${i === parts.length - 1 ? html`<b>${p}</b>` : html`<span>${p}</span>`}`));
  mount($("#topbar-actions"), actions);
}

function renderNav() {
  const a = state.audit, id = a?.id;
  const h = location.hash;
  const item = (href, ico, label, opts = {}) => html`<a href="${href}" class="${h === href || (opts.prefix && h.startsWith(opts.prefix)) ? "active" : ""} ${opts.disabled ? "disabled" : ""}">
      <span class="ico">${ico}</span>${label}${opts.count != null ? html`<span class="count ${opts.hot ? "hot" : ""}">${opts.count}</span>` : ""}</a>`;
  const crit = a ? (a.severity_counts.critical || 0) : 0;
  const run = state.runningId;
  mount($("#nav"), html`
    <div class="nav-label">Workspace</div>
    ${item("#/new", "＋", "New audit")}
    ${run ? item(`#/run/${run}`, "◉", "Live pipeline", { prefix: "#/run/" }) : (h.startsWith("#/run/") ? item(h, "◉", "Live pipeline") : "")}
    ${item("#/history", "🕘", "Audit history")}
    <div class="nav-label">${a ? a.site.name + " audit" : "Current audit"}</div>
    ${item(id ? `#/a/${id}` : "#", "▦", "Dashboard", { disabled: !id })}
    ${item(id ? `#/a/${id}/metric/title_meta` : "#", "◔", "Five metrics", { disabled: !id, prefix: id ? `#/a/${id}/metric` : "x" })}
    ${item(id ? `#/a/${id}/issues` : "#", "⚑", "Issues & fixes", { disabled: !id, prefix: id ? `#/a/${id}/issues` : "x", count: a ? a.issues.length : null, hot: crit > 0 })}
    ${item(id ? `#/a/${id}/projection` : "#", "↗", "Score projection", { disabled: !id })}
    ${item(id ? `#/a/${id}/plan` : "#", "☑", "Action plan", { disabled: !id })}
    ${item(id ? `#/a/${id}/report` : "#", "▤", "Full report", { disabled: !id })}
    <div class="nav-label">API</div>
    <a href="/docs" target="_blank" rel="noopener"><span class="ico">{ }</span>API docs ↗</a>`);
}

async function router() {
  const hash = location.hash || "#/new";
  if (hash === "#" ) return;
  $("#sidebar").classList.remove("open");
  for (const [re, fn] of routes) {
    const m = hash.match(re);
    if (m) {
      renderNav();
      await fn(...m.slice(1));
      renderNav();
      $("#view").focus({ preventScroll: true });
      return;
    }
  }
  location.hash = "#/new";
}

export function setRunning(id) {
  state.runningId = id;
  if (id) localStorage.setItem("rs.running", id); else localStorage.removeItem("rs.running");
  renderNav();
}

async function checkAI() {
  const el = $("#ai-status");
  try {
    const h = await api.health();
    el.className = "sidebar-foot " + (h.ai.enabled ? "on" : "off");
    mount(el, html`<span class="dot"></span><span>${h.ai.enabled ? html`AI ready · ${h.ai.provider} <span class="tiny">(${h.ai.models[0]})</span>` : html`AI off — rule-based fixes`}</span>`);
    el.title = h.ai.enabled ? "LLM writes fixes for verified findings" : h.ai.reason;
  } catch {
    el.className = "sidebar-foot off";
    mount(el, html`<span class="dot"></span><span>Server offline</span>`);
  }
}

$("#menu-btn").addEventListener("click", () => $("#sidebar").classList.toggle("open"));
window.addEventListener("hashchange", router);
if (!location.hash) location.hash = "#/new"; else router();
checkAI();
