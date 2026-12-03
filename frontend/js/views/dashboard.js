import { setCrumbs } from "../app.js";
import { $, $$, html, mount, animate, gauge, donut, bar, sevBadge, passBadge, statusBadge, pathOf, fmtDate, fmtNum,
  METRIC_META, SEVERITIES, SEV_COLOR, cap, plural, statusCode } from "../ui.js";

export function headerActions(a) {
  return html`<a class="btn sm" href="#/a/${a.id}/report">▤ Report</a><a class="btn sm primary" href="#/new">＋ New audit</a>`;
}

export function render(a) {
  setCrumbs([a.site.name, "Dashboard"], headerActions(a));
  const s = a.score, sev = a.severity_counts, total = a.issues.length;
  const order = { critical: 0, high: 1, medium: 2, low: 3 };
  const top = [...a.issues].sort((x, y) => order[x.severity] - order[y.severity] || y.score_gain - x.score_gain).slice(0, 6);
  const actions = a.action_plan.buckets.flatMap((b) => b.actions.map((x) => ({ ...x, bucket: b.label }))).slice(0, 4);
  const view = $("#view");
  mount(view, html`<div class="fade-in">
    <div class="page-head"><div><div class="eyebrow">SEO audit dashboard</div><h1>${a.site.name}</h1>
      <p><a href="${a.site.final_url}" target="_blank" rel="noopener">${a.site.final_url}</a> · audited ${fmtDate(a.started_at)} · ${a.duration_s}s</p></div>
      <div class="row"><a class="btn" href="#/a/${a.id}/projection">↗ Projected score</a><a class="btn primary" href="#/a/${a.id}/plan">☑ Action plan</a></div></div>

    ${!s.complete ? html`<div class="callout warn" style="margin-bottom:18px"><span class="ci">⚠️</span><div>Some metrics could not be measured and contribute 0 points — the score is incomplete, not inflated.</div></div>` : ""}

    <div class="overview-top">
      <div class="card score-card">
        <div class="eyebrow">Overall SEO score</div>
        ${gauge(s.overall)}
        <div class="band ${s.band.tone}">${s.band.label}</div>
        <p class="small muted mt-s">${s.band.summary}</p>
        <p class="tiny faint mt-s">Calculated by code: ${s.formula}</p>
      </div>
      <div class="card site-card">
        <div class="row between wrap"><div class="row"><div class="site-avatar">${a.site.name[0]}</div>
          <div><h3 style="font-size:18px">${a.site.name}</h3><div class="small muted">${a.site.domain}</div></div></div>
          <div class="row wrap">${SEVERITIES.map((k) => html`<span class="badge ${k}">${sev[k] || 0} ${k}</span>`)}</div></div>
        <div class="site-meta">
          <div><div class="k">Pages discovered</div><div class="v">${fmtNum(a.crawl.discovered, 0)}</div></div>
          <div><div class="k">Pages analysed</div><div class="v">${a.crawl.analysed}</div></div>
          <div><div class="k">Crawl errors</div><div class="v" style="color:${a.crawl.failed ? "var(--bad)" : "inherit"}">${a.crawl.failed}</div></div>
          <div><div class="k">Issues detected</div><div class="v">${total}</div></div>
        </div>
        <div class="summary-text">${a.summary}</div>
        ${a.crawl.limit_reached ? html`<p class="tiny muted mt-s">ℹ️ Crawl limit reached (${a.settings.max_pages} pages, depth ${a.settings.max_depth}). Results cover the audited pages only.</p>` : ""}
      </div>
    </div>

    <h2 class="section-title">The five SEO metrics <span class="tiny muted" style="font-weight:500">— click a metric for page-level findings</span></h2>
    <div class="grid g5">${Object.entries(s.metrics).map(([k, m]) => {
      const md = a.metrics[k];
      return html`<div class="card metric-card" data-metric="${k}" tabindex="0" role="link">
        <div class="mc-top"><div class="mc-ico">${METRIC_META[k].icon}</div>${passBadge(md.passed)}</div>
        <div class="mc-name">${m.name}</div>
        <div class="mc-score">${m.score == null ? "—" : fmtNum(m.score)}<small>/100</small></div>
        ${bar(m.score, m.status)}
        <div class="mc-head">${md.headline}</div>
        <div class="mc-foot"><span>${statusBadge(m.status)}</span><span title="${m.weight_reason || ""}">weight ${m.weight} · ${plural(m.issues, "issue")}</span></div></div>`;
    })}</div>

    <div class="grid g2 mt">
      <div class="card"><div class="card-head"><h3>Severity distribution</h3><span class="sub">${total} issues, classified by rules</span></div>
        <div class="donut-wrap">${donut(SEVERITIES.map((k) => ({ label: k, value: sev[k] || 0, color: SEV_COLOR[k] })), 140, 22, html`<b>${total}</b><span class="tiny muted">issues</span>`)}
          <div class="legend">${SEVERITIES.map((k) => html`<div class="li"><span class="sev-dot ${k}"></span>${cap(k)}<span class="tiny muted">${{ critical: "needs immediate attention", high: "fix soon", medium: "reduces quality", low: "minor optimisation" }[k]}</span><b>${sev[k] || 0}</b></div>`)}</div></div></div>
      <div class="card"><div class="card-head"><h3>Score contribution</h3><span class="sub">important metrics carry more points</span></div>
        <div class="contrib">${Object.entries(s.metrics).map(([k, m]) => html`<div class="contrib-row">
          <span>${METRIC_META[k].icon} ${METRIC_META[k].short}</span>
          <div class="stackbar" title="${m.contribution} of ${m.weight} points"><div class="got" style="width:${(m.contribution / m.weight) * 100}%"></div></div>
          <span class="small" style="text-align:right"><b>${fmtNum(m.contribution)}</b>/${m.weight}${m.lost > 0.05 ? html` <span style="color:var(--bad)">−${fmtNum(m.lost)}</span>` : ""}</span></div>`)}
          ${s.reducers.length ? html`<p class="small muted">Biggest score reducer: <b>${s.reducers[0].name}</b> (−${fmtNum(s.reducers[0].lost)} pts)</p>` : ""}</div></div>
    </div>

    <div class="grid g2 mt">
      <div class="card"><div class="card-head"><h3>Most important findings</h3><a class="small" href="#/a/${a.id}/issues">All ${total} issues →</a></div>
        ${top.length ? top.map((i) => html`<div class="issue-line" data-issue="${i.id}">${sevBadge(i.severity)}
          <div style="min-width:0"><div class="il-title">${i.title}</div><div class="il-sub url">${pathOf(i.page_url)} · ${i.measured}</div></div>
          <span class="tiny muted">${i.score_gain ? `+${i.score_gain} pts` : ""}</span></div>`) : html`<div class="empty">🎉 No issues found.</div>`}</div>
      <div class="card"><div class="card-head"><h3>Recommended next actions</h3><a class="small" href="#/a/${a.id}/plan">Full plan →</a></div>
        ${actions.map((x) => html`<div class="issue-line" data-href="#/a/${a.id}/plan"><span class="order" style="width:26px;height:26px;border-radius:8px;background:var(--ink);color:#fff;display:grid;place-items:center;font-weight:700;font-size:12px">${x.order}</span>
          <div style="min-width:0"><div class="il-title">${x.title}</div><div class="il-sub">${x.bucket} · ${x.metric_name} · ${plural(x.pages_count, "page")}</div></div>
          ${x.expected_gain ? html`<span class="gain small">+${x.expected_gain}</span>` : sevBadge(x.severity)}</div>`)}</div>
    </div>

    <div class="grid g2 mt">
      <div class="card"><div class="card-head"><h3>Crawl coverage</h3><span class="sub">crawl failures are separate from SEO issues</span></div>
        <div class="card-pad small stack">
          <div class="row between"><span>robots.txt</span><b>${a.crawl.robots_found ? "found and respected" : "not found (all allowed)"}</b></div>
          <div class="row between"><span>Blocked by robots.txt</span><b>${a.crawl.robots_blocked.length}</b></div>
          <div class="row between"><span>Crawl time</span><b>${a.crawl.elapsed_s}s</b></div>
          <div class="row between"><span>Key pages (home / conversion)</span><b>${Object.keys(a.crawl.key_pages).length}</b></div>
          ${a.crawl.failures.length ? html`<div class="callout bad"><span class="ci">✕</span><div><b>${plural(a.crawl.failures.length, "page")} could not be crawled</b>
            ${a.crawl.failures.slice(0, 5).map((f) => html`<div class="url">${pathOf(f.url)} — ${f.error}</div>`)}</div></div>`
            : html`<div class="callout good"><span class="ci">✓</span><div>Every discovered page within the limits was fetched successfully.</div></div>`}
        </div></div>
      <div class="card"><div class="card-head"><h3>AI assistance</h3>${a.ai.ai_written ? html`<span class="badge ai">✦ ${a.ai.models.join(", ")}</span>` : html`<span class="badge rules">rule-based</span>`}</div>
        <div class="card-pad small stack">
          <div class="row between"><span>Issues with AI-written fixes</span><b>${a.ai.ai_written}</b></div>
          <div class="row between"><span>Rule-based fixes (fallback / outside AI budget)</span><b>${a.ai.fallback}</b></div>
          <div class="row between"><span>Before/after comparisons</span><b>${a.comparisons.length}</b></div>
          <div class="callout ai"><span class="ci">✦</span><div>The LLM never sets scores or measurements. It drafts fixes for verified issues, and code checks the drafts (lengths, verified URLs) before they are shown.</div></div>
          ${!a.ai.enabled ? html`<div class="callout warn"><span class="ci">ℹ️</span><div>AI disabled: ${a.ai.reason}</div></div>` : ""}
        </div></div>
    </div>
  </div>`);
  animate(view);
  $$("[data-metric]", view).forEach((el) => {
    const go = () => (location.hash = `#/a/${a.id}/metric/${el.dataset.metric}`);
    el.addEventListener("click", go); el.addEventListener("keydown", (e) => e.key === "Enter" && go());
  });
  $$("[data-issue]", view).forEach((el) => el.addEventListener("click", () => (location.hash = `#/a/${a.id}/issues/${el.dataset.issue}`)));
  $$("[data-href]", view).forEach((el) => el.addEventListener("click", () => (location.hash = el.dataset.href)));
}
