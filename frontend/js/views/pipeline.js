// Live pipeline: polls /status and redraws stages, counters, crawl feed and the activity log.
import { api } from "../api.js";
import { setCrumbs, setRunning, state } from "../app.js";
import { $, html, mount, pathOf, statusCode, errorState, fmtNum } from "../ui.js";

let timer = null;

const ICON = { done: "✓", failed: "✕", skipped: "–" };
const fmtMs = (ms) => ms == null ? "" : ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`;

export async function render(id) {
  clearTimeout(timer);
  const view = $("#view");
  let since = 0, log = [];
  setCrumbs(["Audits", "Live pipeline"]);
  mount(view, html`<div class="fade-in">
    <div class="card card-pad">
      <div class="run-head">
        <div class="site-avatar" id="avatar">·</div>
        <div style="flex:1;min-width:220px">
          <div class="eyebrow">Audit in progress</div>
          <h1 style="font-size:22px" id="run-title">Starting…</h1>
          <div class="small muted" id="run-sub"></div>
        </div>
        <div style="text-align:right"><div style="font-size:30px;font-weight:800" id="pct">0%</div><div class="tiny muted" id="elapsed">0.0 s</div></div>
      </div>
      <div class="progress-xl mt" id="bar"><span style="width:2%"></span></div>
      <div class="row between mt-s small"><span id="now" class="muted">Preparing…</span><span id="run-actions"></span></div>
    </div>
    <div class="pipe-layout">
      <div class="card"><div class="card-head"><h3>Pipeline</h3><span class="sub">12 stages</span></div><div class="pipeline" id="stages"></div></div>
      <div class="stack" style="min-width:0">
        <div class="counters" id="counters"></div>
        <div class="card"><div class="card-head"><h3>Live crawl</h3><span class="sub" id="feed-sub">pages appear as they are fetched</span></div>
          <div class="feed" id="feed"><div class="empty small">Waiting for the first page…</div></div></div>
        <div class="card"><div class="card-head"><h3>Activity log</h3><span class="sub">what the auditor is doing right now</span></div>
          <div class="console" id="console"></div></div>
      </div>
    </div></div>`);

  const tick = async () => {
    if (!location.hash.startsWith(`#/run/${id}`)) return;
    let s;
    try { s = await api.status(id, since); }
    catch (e) {
      if (e.status === 404) { setRunning(null); mount(view, errorState(new Error("This audit is no longer running (the server may have restarted)."))); return; }
      timer = setTimeout(tick, 2000); return;
    }
    since = s.next; log = log.concat(s.events);
    draw(s, log);
    if (s.state === "completed") {
      setRunning(null); state.audit = null;
      mount($("#run-actions"), html`<a class="btn primary" href="#/a/${id}">Open dashboard →</a>`);
      setTimeout(() => { if (location.hash === `#/run/${id}`) location.hash = `#/a/${id}`; }, 2200);
      return;
    }
    if (s.state === "failed") { setRunning(null); return; }
    timer = setTimeout(tick, 700);
  };
  tick();
}

function draw(s, log) {
  const site = s.site || {};
  $("#avatar").textContent = (site.site_name || site.name || "?")[0];
  $("#run-title").textContent = site.site_name || site.name || "Audit";
  $("#run-sub").textContent = site.url || "";
  $("#pct").textContent = `${s.progress}%`;
  $("#elapsed").textContent = s.elapsed_s != null ? `${s.elapsed_s.toFixed(1)} s elapsed` : "";
  const bar = $("#bar");
  bar.className = "progress-xl " + (s.state === "completed" ? "done" : s.state === "failed" ? "failed" : "");
  bar.firstElementChild.style.width = `${Math.max(2, s.progress)}%`;
  const cur = s.stages.find((x) => x.status === "running");
  $("#now").textContent = s.state === "completed" ? "✓ Audit complete — opening your dashboard…"
    : s.state === "failed" ? `✕ ${s.error?.message || "Audit failed"}` : cur ? `${cur.label} — ${cur.detail}` : "Working…";
  if (s.state === "failed") mount($("#run-actions"), html`<a class="btn" href="#/new">Try another URL</a>`);

  mount($("#stages"), s.stages.map((st, i) => html`<div class="stage ${st.status}">
    <div class="node">${ICON[st.status] || i + 1}</div>
    <div><div class="s-title">${st.label}</div><div class="s-detail">${st.detail}</div>${st.note ? html`<div class="s-note">${st.note}</div>` : ""}</div>
    <div class="s-time">${st.status === "running" ? html`<span class="spinner" style="width:12px;height:12px;color:var(--brand)"></span>` : fmtMs(st.duration_ms)}</div></div>`));

  const c = s.counters || {};
  const box = (v, l, bad) => html`<div class="card counter ${bad && v ? "bad" : ""}"><div class="v">${fmtNum(v, 0)}</div><div class="l">${l}</div></div>`;
  if (s.counters) mount($("#counters"), [box(c.discovered, "Pages discovered"), box(c.crawled, "Pages crawled"), box(c.failed, "Crawl errors", true),
    box(c.links_to_request ? `${c.links_checked}` : c.links_total, c.links_to_request ? `Links checked of ${c.links_to_request}` : "Internal links"),
    box(c.issues || c.broken, c.issues ? "Issues found" : "Broken links", !c.issues)]);

  if (s.feed?.length) {
    const max = Math.max(1500, ...s.feed.map((f) => f.ms || 0));
    $("#feed-sub").textContent = `${s.counters?.crawled ?? s.feed.length} fetched · latest first`;
    mount($("#feed"), [...s.feed].reverse().map((f) => {
      const color = f.error ? "#e0453a" : f.ms > 2500 ? "#e0453a" : f.ms > 1000 ? "#e59a12" : "#22a35a";
      return html`<div class="feed-row">${statusCode(f.status, f.error)}
        <span class="url" title="${f.url}">${pathOf(f.url)}${f.error ? html` <span class="tiny" style="color:var(--bad)">— ${f.error}</span>` : ""}</span>
        <div class="ms-bar"><span style="width:${Math.min(100, ((f.ms || 0) / max) * 100)}%;background:${color}"></span></div>
        <span class="tiny muted" style="text-align:right">${f.ms ? `${Math.round(f.ms)} ms` : "—"}</span></div>`;
    }));
  }
  const con = $("#console");
  const atBottom = con.scrollHeight - con.scrollTop - con.clientHeight < 40;
  mount(con, log.slice(-400).map((e) => html`<div class="ln ${e.level} ${e.msg.startsWith("▶") ? "stage-ln" : ""}"><span class="t">${e.t.toFixed(1).padStart(6, " ")}s</span>${e.msg}</div>`));
  if (atBottom) con.scrollTop = con.scrollHeight;
}
