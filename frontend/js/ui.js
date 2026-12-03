// Rendering helpers. html`` escapes every interpolated value unless it is itself html`` / raw():
// crawled titles, URLs and AI text can never inject markup into the page.
class Raw { constructor(s) { this.s = s; } toString() { return this.s; } }
export const raw = (s) => new Raw(s);
const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
export const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ESC[c]);
const render = (v) => v == null || v === false ? "" : v instanceof Raw ? v.s : Array.isArray(v) ? v.map(render).join("") : esc(v);
export function html(strings, ...vals) {
  let out = "";
  strings.forEach((s, i) => { out += s; if (i < vals.length) out += render(vals[i]); });
  return new Raw(out);
}
export const mount = (el, content) => { el.innerHTML = render(content); };
export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

export function toast(msg) {
  const t = $("#toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("show"), 2600);
}

// ---------- formatting ----------
export const METRIC_META = {
  title_meta: { icon: "🏷️", short: "Titles & Meta" },
  broken_links: { icon: "🔗", short: "Broken Links" },
  performance: { icon: "⚡", short: "Performance" },
  alt_text: { icon: "🖼️", short: "Alt Text" },
  headings: { icon: "📑", short: "Headings" },
};
export const SEVERITIES = ["critical", "high", "medium", "low"];
export const SEV_COLOR = { critical: "#b91c1c", high: "#ea580c", medium: "#ca8a04", low: "#2563eb" };
export const STATUS_LABEL = { good: "Good", needs_work: "Needs work", poor: "Poor", unavailable: "Unavailable" };

export function pathOf(url) {
  try { const u = new URL(url); return (u.pathname || "/") + (u.search || ""); } catch { return url; }
}
export const fmtDate = (iso) => new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
export const fmtNum = (n, d = 1) => (n == null ? "—" : Number(n).toLocaleString(undefined, { maximumFractionDigits: d }));
export const cap = (s) => s ? s[0].toUpperCase() + s.slice(1) : s;
export const plural = (n, w, many) => `${n} ${n === 1 ? w : many || w + "s"}`;

export function tone(score) {
  if (score == null) return "unavailable";
  return score >= 85 ? "good" : score >= 60 ? "needs_work" : "poor";
}
export const toneColor = (t) => ({ good: "#22a35a", needs_work: "#e59a12", poor: "#e0453a", unavailable: "#94a3b8" }[t]);

export const sevBadge = (s) => html`<span class="badge ${s}"><span class="sev-dot ${s}"></span>${cap(s)}</span>`;
export const statusBadge = (st) => html`<span class="badge ${st}">${STATUS_LABEL[st] || st}</span>`;
export const passBadge = (p) => p == null ? html`<span class="badge neutral">n/a</span>`
  : p ? html`<span class="badge pass">✓ Pass</span>` : html`<span class="badge fail">✗ Fail</span>`;
export const sourceBadge = (rec) => !rec ? "" : rec.source === "ai"
  ? html`<span class="badge ai">✦ AI-generated${rec.model ? html` · ${rec.model}` : ""}</span>`
  : html`<span class="badge rules">⚙ Rule-based</span>`;
export function statusCode(code, err) {
  if (err || code == null) return html`<span class="status-code err">ERR</span>`;
  return html`<span class="status-code s${String(code)[0]}">${code}</span>`;
}

// ---------- charts (pure SVG) ----------
export function gauge(score, size = 210, stroke = 16) {
  const r = (size - stroke) / 2, c = 2 * Math.PI * r, pct = Math.max(0, Math.min(100, score || 0)) / 100;
  const color = toneColor(score >= 75 ? "good" : score >= 50 ? "needs_work" : "poor");
  return html`<div class="gauge" style="width:${size}px;height:${size}px">
    <svg viewBox="0 0 ${size} ${size}">
      <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="#edf0f6" stroke-width="${stroke}"/>
      <circle class="gauge-arc" cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${color}" stroke-width="${stroke}"
        stroke-linecap="round" stroke-dasharray="${c}" stroke-dashoffset="${c}" data-target="${c * (1 - pct)}"
        style="transition: stroke-dashoffset 1.1s cubic-bezier(.2,.8,.2,1)"/>
    </svg>
    <div class="center"><div class="num">${score}</div><div class="of">out of 100</div></div>
  </div>`;
}

export function donut(segments, size = 140, stroke = 22, centerHtml = "") {
  const total = segments.reduce((a, s) => a + s.value, 0);
  const r = (size - stroke) / 2, c = 2 * Math.PI * r;
  let offset = 0;
  const arcs = total ? segments.filter((s) => s.value).map((s) => {
    const len = (s.value / total) * c;
    const el = `<circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${s.color}" stroke-width="${stroke}"
      stroke-dasharray="${Math.max(0, len - 2)} ${c}" stroke-dashoffset="${-offset}"><title>${esc(s.label)}: ${s.value}</title></circle>`;
    offset += len; return el;
  }).join("") : "";
  return html`<div class="donut" style="width:${size}px;height:${size}px">
    <svg viewBox="0 0 ${size} ${size}" style="transform:rotate(-90deg)">
      <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="#edf0f6" stroke-width="${stroke}"/>${raw(arcs)}
    </svg><div class="c">${centerHtml}</div></div>`;
}

// Animate gauges and count-up numbers after mounting.
export function animate(root = document) {
  requestAnimationFrame(() => {
    $$(".gauge-arc", root).forEach((a) => { a.style.strokeDashoffset = a.dataset.target; });
    $$("[data-count]", root).forEach((el) => {
      const target = parseFloat(el.dataset.count) || 0, t0 = performance.now(), dur = 1000;
      const step = (t) => {
        const p = Math.min(1, (t - t0) / dur), v = target * (1 - Math.pow(1 - p, 3));
        el.textContent = Number.isInteger(target) ? Math.round(v) : v.toFixed(1);
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
      setTimeout(() => { el.textContent = el.dataset.count; }, dur + 100);   // always end on the exact value
    });
    $$(".bar > span[data-w]", root).forEach((b) => { b.style.width = b.dataset.w; });
  });
}

export const bar = (score, t) => html`<div class="bar ${t || tone(score)}"><span style="width:0" data-w="${Math.max(0, score || 0)}%"></span></div>`;

export const skeleton = () => html`<div class="grid g3">${[1, 2, 3].map(() => html`<div class="skeleton" style="height:140px"></div>`)}</div>
  <div class="skeleton mt" style="height:320px"></div>`;

export function errorState(err, actionHref = "#/new", actionLabel = "Start a new audit") {
  return html`<div class="card empty fade-in"><div class="big">⚠️</div>
    <h3>Something went wrong</h3><p class="mt-s">${err.message || err}</p>
    <a class="btn primary mt" href="${actionHref}">${actionLabel}</a></div>`;
}
