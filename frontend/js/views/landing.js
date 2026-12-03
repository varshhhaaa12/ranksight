import { api } from "../api.js";
import { setCrumbs, setRunning } from "../app.js";
import { $, html, mount, fmtDate, fmtNum, tone } from "../ui.js";

const METRICS = [
  ["🏷️", "Titles & meta descriptions", "Your free advert in Google. Title 30–60 chars, description 70–160, unique per page."],
  ["🔗", "Broken internal links", "Every internal link verified. 4xx/5xx = broken; timeouts are retried, never guessed."],
  ["⚡", "Page load performance", "Time to first byte and HTML response per page, against Google's TTFB guidance."],
  ["🖼️", "Image alt text coverage", "Content images vs. decorative ones, coverage %, and every image that is missing alt."],
  ["📑", "Heading structure", "One clear H1, no skipped levels, no empty headings — the page's table of contents."],
];

export async function render() {
  setCrumbs(["RankSight", "New audit"]);
  const view = $("#view");
  mount(view, html`<div class="fade-in">
    <section class="hero">
      <span class="pill">✦ AI Marketing Intelligence Assistant</span>
      <h1>See exactly what's holding your site back in search — <em>and what to fix first.</em></h1>
      <p class="lead">RankSight crawls your product website, measures five SEO metrics, explains every problem with evidence,
        and turns the findings into AI-assisted fixes and a prioritised plan your marketing team can ship this week.</p>
      <form class="audit-form" id="audit-form" novalidate>
        <label class="field" for="url"><span>🌐</span>
          <input id="url" name="url" type="text" inputmode="url" autocomplete="url" placeholder="https://www.yourproduct.com" aria-label="Website URL" autofocus></label>
        <button class="btn primary lg" id="go" type="submit">Start SEO audit →</button>
      </form>
      <div class="form-extra">
        <label>Pages <select id="pages"><option>10</option><option>20</option><option selected>30</option><option>50</option></select></label>
        <label>Link depth <select id="depth"><option>1</option><option>2</option><option selected>3</option><option>4</option></select></label>
        <span>· Respects robots.txt · polite crawl with rate limiting · nothing on your site is changed</span>
      </div>
      <div id="form-error"></div>
      <div class="examples">Try: ${["https://www.notion.com", "https://cal.com", "https://www.loom.com"].map((u) => html`<button type="button" data-url="${u}">${u.replace("https://", "")}</button>`)}</div>
    </section>

    <h2 class="section-title mt-l">How an audit works</h2>
    <div class="grid g4 steps4">
      ${[["Crawl", "We validate the URL, read robots.txt and crawl your internal pages — you watch every step live."],
         ["Measure", "Five analyzers measure real values per page. The score is calculated by code, never by AI."],
         ["Explain", "Each problem gets a severity, a verified root cause and the HTML evidence behind it."],
         ["Improve", "AI drafts fixes (checked by code), shows before/after, projects the new score and builds the plan."]]
        .map(([t, d], i) => html`<div class="card step"><div class="n">${i + 1}</div><h4>${t}</h4><p>${d}</p></div>`)}
    </div>

    <h2 class="section-title mt-l">The five metrics we measure</h2>
    <div class="grid g5">${METRICS.map(([i, t, d]) => html`<div class="card metric-intro"><div class="mi-ico">${i}</div><h4>${t}</h4><p>${d}</p></div>`)}</div>

    <div class="grid g2 mt-l">
      <div class="card card-pad">
        <h3 style="font-size:15px">Trustworthy by design</h3>
        <ul class="principles mt-s small" style="padding-left:18px;color:var(--ink-2)">
          <li><b>Facts from the crawler, words from AI.</b> Scores and measurements are computed by code; the LLM only writes fixes for verified findings.</li>
          <li><b>AI output is checked.</b> A proposed title must really be 30–60 characters; a replacement link must be a page we saw return HTTP 200.</li>
          <li><b>Honest projections.</b> Projected scores are labelled as simulations and re-measured only by a new audit.</li>
          <li><b>Works without AI.</b> If the LLM is down, every issue still gets a rule-based fix.</li>
        </ul>
      </div>
      <div class="card"><div class="card-head"><h3>Recent audits</h3><a href="#/history" class="small">View all →</a></div><div id="recent"><div class="skeleton" style="height:120px;margin:16px"></div></div></div>
    </div>
  </div>`);

  const input = $("#url"), err = $("#form-error");
  view.querySelectorAll("[data-url]").forEach((b) => b.addEventListener("click", () => { input.value = b.dataset.url; input.focus(); }));
  $("#audit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    mount(err, "");
    const url = input.value.trim();
    if (!url) { mount(err, html`<div class="form-error">Please enter a website URL, for example https://www.notion.com</div>`); return; }
    const btn = $("#go"); btn.disabled = true; mount(btn, html`<span class="spinner"></span> Validating…`);
    try {
      const r = await api.start(url, { max_pages: +$("#pages").value, max_depth: +$("#depth").value });
      setRunning(r.id);
      location.hash = `#/run/${r.id}`;
    } catch (ex) {
      mount(err, html`<div class="form-error"><b>${ex.code === "unsafe_url" ? "Blocked for safety" : "Invalid URL"}:</b> ${ex.message}</div>`);
      btn.disabled = false; mount(btn, "Start SEO audit →");
    }
  });

  try {
    const { audits } = await api.history();
    const done = audits.filter((a) => a.status === "completed").slice(0, 5);
    mount($("#recent"), done.length ? html`<table class="tbl">${done.map((a) => html`<tr class="click" data-id="${a.id}">
        <td><b>${a.site_name}</b><div class="tiny muted">${a.domain}</div></td><td class="small muted">${fmtDate(a.created_at)}</td>
        <td class="num"><b style="color:${a.score >= 75 ? "var(--good)" : a.score >= 50 ? "var(--warn)" : "var(--bad)"}">${fmtNum(a.score)}</b><span class="tiny muted">/100</span></td></tr>`)}</table>`
      : html`<div class="empty small">No audits yet — run your first one above.</div>`);
    view.querySelectorAll("#recent tr[data-id]").forEach((tr) => tr.addEventListener("click", () => (location.hash = `#/a/${tr.dataset.id}`)));
  } catch { mount($("#recent"), html`<div class="empty small">History unavailable.</div>`); }
}
