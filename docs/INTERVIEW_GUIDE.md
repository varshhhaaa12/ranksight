# RankSight — Interview Preparation Guide

Read this the day before the interview and once more an hour before. The RSG brief says they test **judgment, handling ambiguity, use of AI and ownership**: "can you explain every line and change it live". This guide prepares you for exactly that.

---

## 1. Your 60-second pitch (learn it by heart)

> "RankSight audits the SEO of a product website for a marketing team. You enter a URL; it crawls the site politely, measures five SEO metrics on every page, and calculates a score out of 100 **with code, not AI**. Every problem gets a verified cause, a severity with a reason, and the HTML evidence. Then an LLM, Gemini, writes fixes such as better titles, and **my code checks those fixes** before showing them, for example that a new title really is 30–60 characters. It ends with a projected score and a prioritised action plan. I tested it on notion.com: it scored **77.7/100**, and the two critical problems it found, a sales page with no title and a broken link, I confirmed by hand with curl."

## 2. The 2-minute demo path

Landing page → type `notion.com` → **Live pipeline** (point at the stages, counters, live crawl feed) → **Dashboard** (score, five cards, weights) → click **Titles & Meta** (dot chart, table) → **Issues** → open the critical "Missing page title" (verified vs possible cause, *Why CRITICAL?*, evidence) → open a "Title is too short" issue (AI fix, before/after, ✓ length check) → **Projection** (click "Critical + high") → **Action plan** → **Report** → Export PDF.

Backup plan: if Wi-Fi or Gemini fails during the demo, open the saved notion.com audit from **Audit history**. Everything is stored in SQLite.

---

## 3. Numbers to remember

| What | Value |
|---|---|
| notion.com score | **77.7 / 100 (Good)** |
| Pages analysed / discovered | 30 / 459 |
| Issues | 63: 2 critical · 17 high · 24 medium · 20 low |
| Projected score (all simulated fixes) | 96.2 (+18.5), a simulation |
| Weights | Titles & meta 25 · Broken links 25 · Performance 20 · Headings 15 · Alt text 15 |
| Rules | Title 30–60 chars · Meta 70–160 · 0 broken links · TTFB ≤ 800 ms · alt coverage ≥ 95% · exactly one H1 |
| Tests | 42 automated tests (pytest), no live websites or paid APIs needed |
| Pipeline | 12 stages |
| Crawl defaults | 30 pages, depth 3, 4 parallel requests, 0.4 s pause, 12 s timeout |

---

## 4. How every part works (what · why · how · tech · connects to)

| Part | What it does | Why it is needed | How it works | Tech | Connects to |
|---|---|---|---|---|---|
| **URL validator** `url_validator.py` | Checks the URL is a real public website | Stops bad input and SSRF attacks | Format check → block localhost, raw IPs, odd ports, passwords → DNS lookup → reject private IPs. `HostGuard` re-checks **every** request, including redirects | `ipaddress`, `socket` | API (before the job starts), crawler (every request) |
| **Crawler** `crawler.py` | Finds and downloads internal pages | We need the HTML of each page | Reads robots.txt → home page → follows internal links level by level (breadth-first), 4 at a time, pausing between batches; records TTFB and total time | `httpx` async | Extractor, link checker, pipeline |
| **Extractor** `extractor.py` | Pulls facts out of HTML | Analyzers need clean data | BeautifulSoup finds `<title>`, meta description, H1–H6, `<img>` + alt, `<a href>`, and keeps short HTML snippets as evidence | BeautifulSoup | Analyzers |
| **Link checker** `crawler.verify_links` | Decides if each internal link works | RSG metric: zero broken links | Pages we crawled already have a status. Others: HEAD, then GET to confirm any error. 429/503/timeout → retry → "unverified", never "broken" | httpx | Broken-links analyzer |
| **5 analyzers** `analyzers/*.py` | Measure one metric each | One clear file per metric = easy to explain and change | Each returns page rows, issues with evidence, and a `score()` function | Python | Scoring, severity |
| **Scoring** `scoring.py` | Turns metric scores into 0–100 | The brief: "the score must come from your crawler, never the LLM" | Σ metric score × weight / 100; missing data = 0 points; `project()` reuses the same function | Python | Dashboard, projection, plan |
| **Severity** `severity.py` | Critical / high / medium / low | Teams need to know what matters | Base level per problem type → +1 on key pages → +1 if site-wide → capped per type; writes the reason text | Python rules | Issues, action plan |
| **AI service** `ai_service.py` | Writes fixes | Writing good titles and descriptions is a language task | Sends ONLY verified findings, asks for strict JSON, validates every field, checks proposals by code, retries and falls back across models, then to rule-based fixes | Gemini REST via httpx | Issues, before/after |
| **Insights** `insights.py` | Before/after, impact, plan, summary | Turns findings into decisions | Groups issues by type, sorts by severity and simulated score gain, puts them in 3 buckets | Python | Frontend |
| **Pipeline** `pipeline.py` | Runs the 12 stages in order | Live progress + one place that controls the flow | A `Job` object records stage status, timings, counters, log; the UI polls `/status` every 0.7 s | asyncio | API, frontend |
| **API** `main.py` | HTTP endpoints | Brief requires an API that returns JSON | FastAPI + Pydantic: 202 to start, `/status`, full report, projection, compare; clear error codes | FastAPI | Frontend, curl |
| **Database** `database.py` | Saves audits | History and comparisons | One SQLite row per audit, the full report stored as JSON | sqlite3 | API |
| **Frontend** `frontend/` | The web app | Marketers need visuals, not JSON | Plain HTML/CSS/JS modules, hash router, hand-made SVG charts; `html``…`` escapes every value (no XSS) | Vanilla JS | API |

---

## 5. The scoring formula (weighted). Be ready to calculate it on the whiteboard

**Overall = Σ (metric score × weight) / 100**

| Metric | Weight | Why this weight |
|---|---|---|
| Titles & meta descriptions | **25** | RSG-mandatory; it is the text people see and click in Google |
| Broken internal links | **25** | RSG-mandatory; a dead link stops a visitor completely |
| Page load performance | **20** | Slow pages lose visitors, but the page still works |
| Heading structure | **15** | Helps search engines understand the topic |
| Image alt text | **15** | Accessibility and image search; the least direct effect on traffic |

**Worked example:** metric scores 40, 90, 80, 90, 100 →
40×0.25 + 90×0.25 + 80×0.20 + 90×0.15 + 100×0.15 = 10 + 22.5 + 16 + 13.5 + 15 = **77.0**.

How each metric score (0–100) is made:
- **Titles & meta:** (pages with a passing title + pages with a passing description) ÷ (2 × pages) × 100
- **Broken links:** 100 − 10 per unique broken link (minimum 0)
- **Performance:** each page gets 100 / 50 / 0 for TTFB and for HTML time (good / needs improvement / poor); average
- **Alt text:** content images with alt ÷ content images × 100 (decorative images excluded)
- **Headings:** each page starts at 100: −60 no H1, −30 several H1s, −20 skipped levels, −10 empty headings; average

**Why not equal weights?** "With equal weights, a missing alt text on a decorative-looking image cost the same as a broken link on a product page. That is not how a marketer thinks. I gave the two RSG-mandatory metrics the most weight, and kept the weights in one dictionary with a test that they add up to 100, so the team can re-balance them."

**Likely follow-up:** "Aren't the weights subjective?" → "Yes, they are a judgment call, which is why they are written down with a reason each, shown in the UI, and changeable in one place. A better version would let each customer choose them, or learn them from traffic data."

---

## 6. Questions you will probably get, with good answers

### About the brief and your decisions
- **What was unclear in the brief, and what did you do?** → "How to turn pass rules into a score, whether the score is per page or site-wide, and what the 'action list' should contain. I wrote every assumption in DECISIONS.md." Give one example: broken links = 100 − 10 per link.
- **Why these three extra metrics?** → They affect visitors and search directly, they can be measured objectively from HTML, and a marketer can act on them.
- **Why notion.com?** → A real product site with conversion pages; it is mature, so the problems that survive at scale are the interesting ones; it is crawlable.

### SEO basics (they said no prior SEO knowledge is expected, but know these)
- **Title tag** → the blue headline in Google. **Meta description** → the grey text under it.
- **Why 30–60 characters?** → Google cuts off titles at roughly 600 px, about 60 characters.
- **What is TTFB?** → Time to first byte: how long the server takes to start answering.
- **Core Web Vitals?** → LCP (loading), INP (responsiveness), CLS (layout shift), measured in real browsers. "I do NOT measure these; I say so clearly in the UI. Optional PageSpeed data covers the home page."
- **Why does alt text matter?** → Screen readers for blind users, plus image search.
- **Why one H1?** → It states the main topic. HTML5 allows several, so I treat one H1 as best practice, not as an error that breaks the page.
- **robots.txt?** → The site's rules for crawlers; we obey it and its crawl-delay.

### Crawler
- **How do you avoid crawling the same page twice?** → A `dedupe_key` that ignores the scheme, `www.` and the trailing slash, plus a check that skips a page whose *final* URL was already analysed (a bug I found with a test: a redirect and its target were fetched in the same batch).
- **How do you not overload a site?** → 4 parallel requests, a 0.4 s pause between batches, robots.txt crawl-delay (capped at 3 s), timeouts, page, depth and time limits.
- **Why is a 503 not a broken link?** → It is often temporary. Two attempts, then "unverified". Only real, confirmed 4xx/5xx errors count as broken.
- **Why HEAD then GET?** → HEAD is cheaper, but some servers answer HEAD wrongly, so every error is confirmed with GET.
- **JavaScript-rendered sites?** → We see the server HTML only, like many crawlers do on their first pass. A headless browser would be the next step.

### AI
- **Why not let the LLM calculate the score?** → It is not reproducible, it can make up numbers, and it never saw the page. The brief also forbids it.
- **How do you stop hallucinations?** → It only receives verified findings; the reply must be strict JSON with known issue IDs; title and description lengths are re-counted by code; a replacement link must be in our list of pages that returned HTTP 200, otherwise it is discarded.
- **What if Gemini is down?** → Retry the same model on 503/429 → next model → rule-based fix. The audit never fails because of AI.
- **Why Gemini?** → It has a free tier and a JSON output mode. The code also supports Groq through one setting.

### Security
- **What is SSRF?** → Tricking our server into requesting internal addresses (localhost, 169.254.169.254 cloud metadata, 192.168.x.x). Blocked at input and re-checked on every request and redirect.
- **Known gap?** → DNS rebinding (the DNS answer changes between the check and the connection). It is documented in the README.
- **XSS?** → Crawled titles could contain `<script>`. Every value is escaped by the `html``…`` template helper.
- **API keys?** → Only in `.env` on the server, never sent to the browser; `.env` is in `.gitignore`.

### Testing
- **What do your tests cover?** → URL validation, extraction (including malformed HTML), every analyzer, crawler behaviour on a fake website (404 vs redirect vs 503), scoring and weights, severity, AI failures (down, invalid JSON, invented URL, title too long), and the API end to end.
- **How do you test without the internet?** → `httpx.MockTransport` serves a fake site; a fake LLM function returns fixed JSON.
- **Show an edge case.** → An empty one-page website still audits; an unreachable home page is a crawl failure, not an SEO issue.

### Architecture and scaling
- **Why FastAPI?** → Async, automatic request validation (422 errors), free API docs at `/docs`.
- **Why SQLite?** → Zero setup; the full report is stored as JSON; enough for one user.
- **Why polling instead of WebSockets?** → Simplest thing that works; Server-Sent Events would be next.
- **How would you scale to 1,000 users?** → A job queue (Redis + workers), Postgres, per-domain rate limits, caching, a headless browser pool.

### About your AI usage (be honest; they will check)
- Name 2–3 mistakes from AI_USAGE.md and **how you caught them**:
  1. A severity rule marked every menu page as "key", which produced 10 false critical issues. Caught by reading the severity reasons on a real run.
  2. The raw-IP safety check raised an error inside `try/except ValueError`, so the check was skipped. Caught by sending bad URLs to the running API.
  3. A redirect and its target were analysed twice. Caught by a test.
- **What did you check without AI?** → Say what you personally did (see section 9).

---

## 7. Live-change drills: practise each one at least once

| They ask… | You change… | Then run |
|---|---|---|
| "Make broken links worth 30 points" | `backend/app/scoring.py` → `WEIGHTS` (take 5 from another metric so the total stays 100) | `python -m pytest tests/test_scoring_severity.py -q` |
| "Titles should be 40–65 characters" | `backend/app/analyzers/title_meta.py` → `TITLE_MIN, TITLE_MAX` | `python -m pytest -q`, then re-run an audit |
| "TTFB threshold 600 ms" | `analyzers/performance.py` → `TTFB_GOOD` | tests + audit |
| "Missing meta description should be HIGH" | `backend/app/severity.py` → `BASE["meta_missing"] = "high"` | tests |
| "Turn the AI off" | `.env` → `LLM_PROVIDER=none` and restart | audit still works with rule-based fixes |
| "Use Groq instead" | `.env` → `LLM_PROVIDER=groq`, `GROQ_API_KEY=…` | restart |
| "Crawl 50 pages" | the landing page dropdown, or `.env` `MAX_PAGES=50` | — |
| "Broken-link penalty 15 instead of 10" | `analyzers/broken_links.py` → `PENALTY_PER_BROKEN` | tests (one will fail: update its expected value and explain why) |

Restart the server after Python changes: `Ctrl+C`, then `uvicorn backend.app.main:app --port 8000`. Frontend changes need only a browser refresh.

---

## 8. Weak spots: say them before they find them

- Performance is **one** sample per page from **one** location. It is not Core Web Vitals.
- Key pages are guessed from URL words (pricing, product, contact…).
- Only 30 pages and 250 extra link checks by default. Coverage is always shown.
- Weights are a reasoned judgment, not data-driven.
- Running jobs live in memory; a server restart loses an audit in progress (finished audits are saved).
- Pages rendered by JavaScript are judged on their server HTML.

Saying "here is the limitation and here is how I would fix it" scores better than pretending there is none.

---

## 9. Before the interview: checklist

- [ ] Put your name on slide 1 of `docs/RankSight_Presentation.pptx`.
- [ ] Fill in the "Student to complete" line in `AI_USAGE.md` with something **you** checked by hand (for example, re-calculating the notion.com score from the five metric scores and weights on paper).
- [ ] Run `python -m pytest -q` and see all tests pass.
- [ ] Start the app, run one audit, and open the saved notion.com audit.
- [ ] Practise the pitch (section 1) out loud twice.
- [ ] Do 3 drills from section 7 without looking at this guide.
- [ ] Commit your work with your own messages (`git add -A && git commit -m "…"`). The brief says they read the commit history.

---

## 10. Mini glossary

| Term | Plain meaning |
|---|---|
| Crawl | Automatically visiting pages by following links |
| BFS (breadth-first) | Visit all pages 1 click away, then 2 clicks away, … |
| HTTP status | 200 OK · 301/302 redirect · 404 not found · 5xx server error |
| TTFB | Time until the server starts answering |
| SSRF | Making a server request addresses it should not |
| XSS | Injecting a script into a web page |
| Deterministic | Same input → same output, every time |
| Projection | "What would the score be if these were fixed", calculated, not measured |
| Fallback | The plan B that runs when the main thing fails |
| Pydantic | Checks the shape of request data and returns 422 if it is wrong |
