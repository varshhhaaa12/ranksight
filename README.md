# RankSight — AI Marketing Intelligence Assistant

RankSight audits the SEO of a product website for a marketing team. You enter a URL and it:

1. **Crawls** the site politely (robots.txt, rate limits, SSRF protection). A live pipeline view shows every step.
2. **Measures five SEO metrics** on every page: titles & meta descriptions, broken internal links, page response performance, image alt-text coverage and heading structure.
3. **Scores the site out of 100** with deterministic, **weighted** code: Titles & meta 25 · Broken links 25 · Performance 20 · Headings 15 · Alt text 15. The LLM never sets a number.
4. **Explains every problem**: the verified root cause vs. possible reasons, a rule-based severity with its reasoning, and the HTML/HTTP evidence.
5. **Uses an LLM (Gemini or Groq) to write fixes** for verified findings: rewritten titles, meta descriptions, alt texts and H1s. Code checks every proposal, e.g. a title must really be 30–60 characters, and a replacement link must be a page we saw return HTTP 200.
6. Shows a **before/after comparison**, the **expected impact**, a **projected score** (a clearly labelled simulation from the same scoring engine) and a **prioritised action plan**: Fix immediately / This week / Plan.
7. Exports a **13-section report** (PDF via the browser's print function, plus JSON) and keeps an **audit history** that can compare two runs of the same site.

> Real results for notion.com are in [RESULTS.md](RESULTS.md). Decisions are in [DECISIONS.md](DECISIONS.md), AI usage in [AI_USAGE.md](AI_USAGE.md), the demo plan in [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) and interview notes in [docs/INTERVIEW_GUIDE.md](docs/INTERVIEW_GUIDE.md).

## Technology stack

| Layer | Choice | Why |
|---|---|---|
| Backend | Python 3.12, **FastAPI**, Pydantic | Async, automatic request validation (422s) and free OpenAPI docs at `/docs` |
| Crawling | **httpx** (async), `urllib.robotparser` | Several pages in parallel, with timeouts and a hook to check every request (SSRF) |
| HTML parsing | **BeautifulSoup** (`html.parser`) | Tolerates malformed HTML; no native dependencies |
| Database | **SQLite** (`sqlite3` from the standard library) | Zero setup; one row per audit, with the report stored as JSON |
| AI | Gemini REST API (or Groq), called with httpx | No SDK needed; JSON mode; fallback across several models |
| Frontend | **Plain HTML + CSS + JavaScript (ES modules)** | No build step; served by FastAPI; SVG charts drawn by hand |
| Tests | pytest + `httpx.MockTransport` + a fake LLM | Tests never hit a real website or a paid API |

## Architecture

```
Browser (frontend/)                          FastAPI (backend/app/main.py)
 ├ Landing → POST /api/audits ─────────────▶ validate URL + DNS (url_validator.py) → 202 + job id
 ├ Live pipeline ◀── poll GET /status ─────── pipeline.Job (stages, counters, crawl feed, log)
 └ Dashboard / Metrics / Issues /                  │ runs in the background (asyncio task)
   Projection / Plan / Report / History            ▼
                                    pipeline.run_audit()
   1 validate → 2 robots.txt → 3 crawl ─────────── crawler.py  (BFS, timing, extractor.py)
   4 verify links ──────────────────────────────── crawler.verify_links (HEAD→GET, retries)
   5 analyzers/ title_meta · broken_links · performance · alt_text · headings
   6 PageSpeed (optional) ──────────────────────── pagespeed.py
   7 score ─────────────────────────────────────── scoring.py   (same engine for projection)
   8 severity + root cause + evidence ──────────── severity.py, issues.py (catalog)
   9 AI fixes (validated) / rule fallback ──────── ai_service.py, rules_fallback.py
  10 projection · 11 before/after + impact + plan ─ scoring.project, insights.py
  12 save ──────────────────────────────────────── database.py (SQLite)
```

| Module | What it does |
|---|---|
| `url_validator.py` | Checks URL format, blocks localhost, private IPs, raw IPs, credentials and odd ports; resolves DNS; `HostGuard` re-checks **every** request, including redirects |
| `crawler.py` | Breadth-first crawl within one site (www/non-www treated as the same site), respects robots.txt and crawl-delay, depth/page/time limits, deduplication, TTFB + total time per page; link verification with retries |
| `extractor.py` | Extracts title, meta description, headings, images (alt / decorative) and links, plus HTML snippets kept as evidence |
| `analyzers/*.py` | One file per metric: measured values, per-page rows, issues, and a `score()` function |
| `issues.py` | Issue model + catalog: description, verified cause, possible causes, SEO and UX impact for each problem type |
| `severity.py` | Deterministic severity: base level per type → +1 on key pages (home/conversion) → +1 if site-wide → capped per type |
| `scoring.py` | Weighted score (25/25/20/15/15, must total 100; one `WEIGHTS` dict); unmeasurable metrics earn 0 and are flagged; `project()` re-scores with selected issues treated as resolved |
| `ai_service.py` | Prompt from verified findings only, JSON reply validated, proposals checked by code, model fallback and retry, rule-based fallback |
| `insights.py` | Before/after comparisons, impact statements, action plan, executive summary |
| `pipeline.py` | Orchestrates the 12 stages, records timing and the live log, compares audits |

## Prerequisites
- Python 3.10+ (developed on 3.12)
- Optional: a free Gemini API key (https://aistudio.google.com/apikey) or a Groq key. Without one, every issue still gets a rule-based fix.

## Install & run

```bash
cd ranksight
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # then put your GEMINI_API_KEY in .env
uvicorn backend.app.main:app --port 8000
```

Then open **http://localhost:8000**. The backend serves the frontend too, so there is no separate frontend server. API docs are at http://localhost:8000/docs.

### Environment variables (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` | `gemini` | `gemini`, `groq` or `none` (rule-based fixes only) |
| `GEMINI_API_KEY` / `GROQ_API_KEY` | — | API key for the chosen provider. Never sent to the browser |
| `LLM_MODEL` | provider default | Main model (`gemini-3.8-flash` / `llama-3.3-70b-versatile`) |
| `LLM_FALLBACK_MODELS` | `gemini-3.5-flash-lite,gemini-3.5-flash` | Tried when the main model is overloaded |
| `AI_MAX_ISSUES` | `24` | Issues that get AI fixes automatically (others: the "Generate AI fix" button) |
| `MAX_PAGES` / `MAX_DEPTH` | `30` / `3` | Crawl limits (the UI can choose up to 100 pages / depth 5) |
| `CONCURRENCY` / `CRAWL_DELAY` | `4` / `0.4` | Parallel requests and pause between batches (seconds) |
| `REQUEST_TIMEOUT` | `12` | Seconds per request |
| `MAX_LINK_CHECKS` | `250` | Extra requests allowed for verifying links that were not crawled |
| `FORCE_IPV4` | `false` | Set `true` if your network's IPv6 is broken |
| `ENABLE_PAGESPEED` / `PAGESPEED_API_KEY` | `false` | Adds Google PageSpeed Insights lab data for the home page (shown, not scored) |
| `DATABASE_PATH` | `data/ranksight.db` | SQLite history file |

## Run the tests

```bash
python -m pytest -q
```
42 tests cover URL validation (valid, invalid, unsafe, missing), extraction and malformed HTML, every analyzer, the crawler on a mocked site (404 vs redirect vs 503-unverified, duplicates, unreachable or empty site), the weighted scoring engine and projection, severity rules, LLM failure / invalid JSON / invented URLs / over-long AI titles, and the API end-to-end.

## API

All errors look like `{"error": {"code": "...", "message": "..."}}`.

| Method & path | Purpose | Success | Errors |
|---|---|---|---|
| `POST /api/audits` `{"url", "max_pages"?, "max_depth"?}` | Start an audit in the background | `202 {id, status_url, report_url, site}` | `400 invalid_url / unsafe_url`, `422 missing_url / invalid_input` |
| `GET /api/audits/{id}/status?since=n` | Live pipeline state: stages, counters, events, crawl feed | `200` | `404` |
| `GET /api/audits/{id}` | Full audit report (JSON) | `200` | `409 in_progress`, `422 site_unreachable`, `404` |
| `POST /api/audit` `{"url"}` | Run synchronously and return the full report in one call | `200` | `400`, `422`, `502 site_unreachable`, `504` timeout |
| `GET /api/audits` | Audit history | `200 {audits: [...]}` | |
| `POST /api/audits/{id}/projection` `{"issue_ids": [...]}` | Projected score for chosen fixes | `200` | `404` |
| `POST /api/audits/{id}/issues/{issue_id}/ai` | Generate an AI fix for one issue | `200 {issue, comparison}` | `404` |
| `GET /api/compare?a=ID&b=ID` | Compare two audits of the same site | `200` | `400 different_sites`, `404` |
| `GET /api/health` | Service + AI configuration | `200` | |

**Report schema (top-level keys):** `id, schema_version, status, site{name,url,domain,final_url}, started_at, finished_at, duration_s, settings, summary, crawl{discovered,crawled,analysed,failed,failures[],pages[],key_pages,…}, score{overall,band,metrics{key:{score,weight,contribution,status}},complete,reducers,formula}, metrics{title_meta|broken_links|performance|alt_text|headings: {passed,headline,values[],thresholds[],method,why,limitations,pages[],facts}}, issues[{id,key,metric,type,title,description,page_url,element,snippet,measured,expected,root_cause{verified,possible[]},impact{seo,ux},evidence[],severity,severity_reason,affects_score,projectable,score_gain,recommendation{source,model,solution,why,steps[],proposed,check,…},impact_analysis{…}}], severity_counts, comparisons[], projection, action_plan{buckets[{key,label,actions[]}]}, ai, pipeline[]`.

### Example

```bash
curl -s -X POST localhost:8000/api/audits -H 'content-type: application/json' \
     -d '{"url":"https://www.notion.com","max_pages":20}'
# {"id":"37121ca5c3dc","status_url":"/api/audits/37121ca5c3dc/status",...}

curl -s localhost:8000/api/audits/37121ca5c3dc | jq '.score.overall, .severity_counts'

curl -s -X POST localhost:8000/api/audits -H 'content-type: application/json' -d '{"url":"http://localhost"}'
# 400 {"error":{"code":"unsafe_url","message":"Local and internal addresses cannot be audited."}}
```

Regenerate the RESULTS tables from any stored audit: `python -m scripts.results_md <audit_id>`.

## Project structure

```
ranksight/
├── backend/app/            FastAPI app, pipeline, crawler, analyzers/, scoring, severity, AI, DB
├── frontend/               index.html, css/app.css, js/ (app.js router, api.js, ui.js, views/*.js)
├── tests/                  pytest suite + fakesite.py (mocked website)
├── scripts/results_md.py   renders RESULTS.md tables from a saved audit
├── docs/                   DEMO_SCRIPT.md, INTERVIEW_GUIDE.md
├── README.md  RESULTS.md  DECISIONS.md  AI_USAGE.md
└── .env.example  requirements.txt  .gitignore
```

## Known limitations
- Performance is a server-response measurement (TTFB + HTML download), **not** Core Web Vitals. Optional PageSpeed data covers the home page only.
- Pages that render their content with JavaScript are judged on their server HTML. This is also what many crawlers see first.
- Jobs run in-process. If the server restarts, a running audit is lost (finished audits are in SQLite).
- The SSRF guard checks DNS before each request; a DNS-rebinding attack between the check and the connection is not fully prevented.
