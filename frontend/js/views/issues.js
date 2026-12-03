import { api } from "../api.js";
import { setCrumbs, setAudit } from "../app.js";
import { headerActions } from "./dashboard.js";
import { outline } from "./metric.js";
import { $, $$, html, mount, sevBadge, sourceBadge, pathOf, METRIC_META, SEVERITIES, cap, toast, plural } from "../ui.js";

const filters = { sev: "all", metric: "all", q: "" };
const ORDER = { critical: 0, high: 1, medium: 2, low: 3 };

export function render(a, iid) {
  setCrumbs([a.site.name, "Issues & fixes"], headerActions(a));
  const sorted = [...a.issues].sort((x, y) => ORDER[x.severity] - ORDER[y.severity] || y.score_gain - x.score_gain);
  const view = $("#view");
  if (!sorted.length) {
    mount(view, html`<div class="card empty"><div class="big">🎉</div><h3>No SEO issues detected</h3><p>Every measured page passed all five metrics.</p></div>`);
    return;
  }
  const current = sorted.find((i) => i.id === iid) || sorted[0];
  mount(view, html`<div class="fade-in">
    <div class="page-head"><div><div class="eyebrow">Detailed issue analysis</div><h1>Issues & fixes</h1>
      <p>Each problem with its root cause, severity, evidence, AI-proposed fix, before/after comparison and expected impact.</p></div></div>
    <div class="ws">
      <div class="card ws-list">
        <div class="ws-filters">
          <input class="input" id="q" placeholder="Search issues or pages…" value="${filters.q}">
          <div class="row wrap">${["all", ...SEVERITIES].map((s) => html`<button class="chip ${filters.sev === s ? "active" : ""}" data-sev="${s}">${s === "all" ? "All" : html`<span class="sev-dot ${s}"></span>${cap(s)}`}
            <span class="tiny">${s === "all" ? a.issues.length : a.severity_counts[s] || 0}</span></button>`)}</div>
          <select class="input" id="metric-f"><option value="all">All five metrics</option>
            ${Object.entries(METRIC_META).map(([k, m]) => html`<option value="${k}" ${filters.metric === k ? "selected" : ""}>${m.icon} ${m.short}</option>`)}</select>
        </div>
        <div class="ws-items" id="items"></div>
      </div>
      <div class="card" id="detail"></div>
    </div></div>`);

  const drawList = () => {
    const q = filters.q.toLowerCase();
    const list = sorted.filter((i) => (filters.sev === "all" || i.severity === filters.sev) && (filters.metric === "all" || i.metric === filters.metric)
      && (!q || (i.title + i.page_url + i.measured + i.id).toLowerCase().includes(q)));
    mount($("#items"), list.length ? list.map((i) => html`<div class="ws-item ${i.id === current.id ? "active" : ""}" data-id="${i.id}">
        <div class="t"><span class="sev-dot ${i.severity}"></span>${i.title}</div>
        <div class="p">${pathOf(i.page_url)}</div>
        <div class="m">${METRIC_META[i.metric].icon} ${i.id} · ${i.measured}${i.recommendation?.source === "ai" ? html` · <span style="color:var(--ai)">✦ AI fix</span>` : ""}</div></div>`)
      : html`<div class="empty small">No issues match these filters.</div>`);
    $$(".ws-item", view).forEach((el) => el.addEventListener("click", () => { location.hash = `#/a/${a.id}/issues/${el.dataset.id}`; }));
  };
  drawList();
  $("#q").addEventListener("input", (e) => { filters.q = e.target.value; drawList(); });
  $$("[data-sev]", view).forEach((b) => b.addEventListener("click", () => { filters.sev = b.dataset.sev; render(a, current.id); }));
  $("#metric-f").addEventListener("change", (e) => { filters.metric = e.target.value; drawList(); });
  drawDetail(a, current);
  $(".ws-item.active", view)?.scrollIntoView({ block: "nearest" });
}

function drawDetail(a, i) {
  const rec = i.recommendation || {}, cmp = a.comparisons.find((c) => c.issue_id === i.id), imp = i.impact_analysis || {};
  const keyPage = a.crawl.key_pages[i.page_url];
  mount($("#detail"), html`<div class="fade-in">
    <div class="detail-hero">
      <div class="row wrap">${sevBadge(i.severity)}<span class="badge neutral">${METRIC_META[i.metric].icon} ${a.metrics[i.metric].name}</span>
        <span class="badge neutral">${i.id}</span>${keyPage ? html`<span class="badge warn">★ Key page: ${keyPage}</span>` : ""}</div>
      <h2>${i.title}</h2>
      <p style="color:var(--ink-2)">${i.description}</p>
      <div class="mt-s small"><span class="muted">Affected page:</span> <a class="url" href="${i.page_url}" target="_blank" rel="noopener">${i.page_url} ↗</a>
        ${i.pages_affected > 1 ? html` <span class="badge neutral">${plural(i.pages_affected, i.type === "broken_link" ? "source page" : "page")} affected</span>` : ""}</div>
    </div>

    <div class="detail-section"><h3>📏 Detected condition</h3>
      <div class="facts">
        <div class="fact"><div class="k">Element / resource</div><div class="v mono">${i.element}</div></div>
        <div class="fact bad"><div class="k">Actual measured value</div><div class="v">${i.measured}</div></div>
        <div class="fact good"><div class="k">Expected value</div><div class="v">${i.expected}</div></div>
      </div></div>

    <div class="detail-section"><h3>🔍 Why it happened</h3>
      <div class="cause">
        <div class="box verified"><h4><span class="badge verified">✓ Verified by crawler</span></h4><p>${i.root_cause.verified}</p></div>
        <div class="box possible"><h4><span class="badge neutral">? Possible reasons — not verified</span></h4><ul class="small">${i.root_cause.possible.map((p) => html`<li>${p}</li>`)}</ul></div>
      </div>
      <div class="impact-grid mt-s">
        <div class="fact"><div class="k">Possible SEO impact</div><div class="v">${i.impact.seo}</div></div>
        <div class="fact"><div class="k">Possible user-experience impact</div><div class="v">${i.impact.ux}</div></div>
      </div></div>

    <div class="detail-section"><h3>⚖️ Why ${i.severity.toUpperCase()}?</h3>
      <div class="callout"><span class="ci">${sevBadge(i.severity)}</span><div class="small">${i.severity_reason}</div></div></div>

    <div class="detail-section"><h3>🧾 Supporting evidence</h3>
      <table class="tbl evidence-table">${i.evidence.map((e) => html`<tr><td>${e.label}</td><td class="${/^https?:/.test(e.value) ? "url" : ""}">${e.value}</td></tr>`)}</table>
      ${i.snippet ? html`<div class="tiny muted mt">HTML snippet extracted from the page</div><pre class="code mt-s">${i.snippet}</pre>` : ""}
      ${i.type.startsWith("alt_") && i.extra.images?.length ? html`<div class="tiny muted mt">Affected images</div>${i.extra.images.map((im) => html`<pre class="code mt-s">${im.snippet}</pre>`)}` : ""}
    </div>

    <div class="detail-section"><h3>💡 Recommended solution ${sourceBadge(rec)}</h3>
      <p style="font-size:15px;font-weight:600">${rec.solution}</p>
      ${rec.why ? html`<p class="small mt-s" style="color:var(--ink-2)"><b>Why this fix:</b> ${rec.why}</p>` : ""}
      <ol class="steps mt">${(rec.steps || []).map((s) => html`<li>${s}</li>`)}</ol>
      ${rec.note ? html`<div class="callout warn mt-s"><span class="ci">ℹ️</span><div class="small">${rec.note}</div></div>` : ""}
      ${rec.source !== "ai" ? html`<div class="row mt"><button class="btn ai" id="gen-ai">✦ Generate AI fix for this issue</button><span class="tiny muted">Uses only the verified evidence above.</span></div>` : ""}
    </div>

    <div class="detail-section"><h3>⇄ Before & after</h3>${cmp ? beforeAfter(cmp, a) : html`<p class="small muted">No content-level correction applies to this issue (e.g. server performance or a link with no verified replacement). Follow the steps above.</p>`}</div>

    <div class="detail-section"><h3>📈 Expected impact</h3>
      <div class="impact-grid">
        <div class="fact"><div class="k">Current situation</div><div class="v">${imp.current}</div></div>
        <div class="fact"><div class="k">Proposed improvement</div><div class="v">${imp.proposed}</div></div>
        <div class="fact"><div class="k">Expected technical improvement (measurable)</div><div class="v">${imp.technical}</div></div>
        <div class="fact"><div class="k">Potential SEO benefit</div><div class="v">${imp.seo}</div></div>
        <div class="fact"><div class="k">Potential user-experience benefit</div><div class="v">${imp.ux}</div></div>
        <div class="fact"><div class="k">Assumptions & uncertainty</div><div class="v">${imp.assumptions}</div></div>
      </div>
      <p class="tiny muted mt-s">⚠ ${imp.disclaimer}</p></div>
  </div>`);
  $("#gen-ai")?.addEventListener("click", async (e) => {
    const b = e.currentTarget; b.disabled = true; mount(b, html`<span class="spinner"></span> Asking the AI…`);
    try {
      const r = await api.aiFix(a.id, i.id);
      Object.assign(i, r.issue);
      a.comparisons = a.comparisons.filter((c) => c.issue_id !== i.id).concat(r.comparison ? [r.comparison] : []);
      setAudit(a);
      toast(r.issue.recommendation.source === "ai" ? "AI fix generated and validated" : "AI unavailable — kept the rule-based fix");
      drawDetail(a, i);
    } catch (ex) { toast(ex.message); b.disabled = false; mount(b, "✦ Generate AI fix for this issue"); }
  });
}

export function beforeAfter(c, a) {
  const label = c.ai_generated ? html`<span class="badge ai">✦ AI-generated proposal</span>` : html`<span class="badge verified">⚙ Computed by code</span>`;
  const check = c.after.check ? html`<span class="badge ${c.after.check.passed ? "pass" : "fail"}">${c.after.check.passed ? "✓" : "✗"} ${c.after.check.detail}</span>` : "";
  let before, after;
  const site = a.site.domain;
  const serp = (title, desc, url) => html`<div class="serp"><div class="s-url">${site} › ${pathOf(url).replace(/^\//, "").split("?")[0] || ""}</div>
    <div class="s-title">${(title || "(no title — Google chooses one)").slice(0, 62)}${(title || "").length > 62 ? "…" : ""}</div>
    <div class="s-desc">${(desc || "No description — Google picks text from the page.").slice(0, 158)}${(desc || "").length > 158 ? "…" : ""}</div></div>`;
  const iss = a.issues.find((x) => x.id === c.issue_id);
  if (c.kind === "title" || c.kind === "meta") {
    const curT = iss.extra.current_title, curM = iss.extra.current_meta;
    before = html`<div class="content ${c.before.content ? "" : "none"}">${c.before.content || "— none —"}</div>${serp(curT, curM, c.page_url)}`;
    after = html`<div class="content">${c.after.content}</div>${serp(c.kind === "title" ? c.after.content : curT, c.kind === "meta" ? c.after.content : curM, c.page_url)}`;
  } else if (c.kind === "headings") {
    before = outline(c.before.content || []);
    let prev = 0;
    after = html`<div class="outline">${c.after.content.map((h, n) => { const orig = (c.before.content || [])[n]; const changed = !orig || orig.level !== h.level; prev = h.level;
      return html`<div class="h" style="padding-left:${(h.level - 1) * 16}px"><span class="lvl ${changed ? "fixed" : ""}">H${h.level}</span><span>${h.text || html`<i class="faint">(empty)</i>`}</span></div>`; })}</div>`;
  } else if (c.kind === "alt") {
    before = html`${c.after.content.map((x) => html`<div class="content none mono" style="margin-bottom:6px;font-size:12px">&lt;img src="…${x.src.split("/").pop().slice(-40)}" ${x.before == null ? "" : html`alt="${x.before}"`}&gt;</div>`)}`;
    after = html`${c.after.content.map((x) => html`<div class="content" style="margin-bottom:6px;font-size:13px">alt="${x.alt}"</div>`)}`;
  } else if (c.kind === "link") {
    before = html`<div class="content none url">${c.before.content}</div><div class="meta-line">Returns HTTP ${iss.extra.status}</div>`;
    after = html`<div class="content url">${c.after.content}</div><div class="meta-line">Returned HTTP 200 during this crawl</div>`;
  }
  return html`<div class="ba">
    <div class="before"><div class="lbl">✕ Before — current website</div>${before}
      <div class="meta-line"><b>Measured:</b> ${c.before.measured}</div><div class="why">${c.before.why_fails}</div></div>
    <div class="after"><div class="lbl">✓ After — proposed ${label}</div>${after}
      <div class="meta-line">${check}</div><div class="why">${c.after.why_better}</div>
      <div class="meta-line"><b>Expected:</b> ${c.after.expected}</div></div>
  </div><p class="tiny muted mt-s">ⓘ ${c.note} Proposals are suggestions until the website owner implements them.</p>`;
}
