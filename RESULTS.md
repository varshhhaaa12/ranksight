# RESULTS — SEO audit of notion.com

## Website selected: https://www.notion.com

**Why Notion?**
- **It is a real product website with a real marketing team.** Notion's site has every page type a MarTech audit should cover: a home page, product and feature pages, pricing/enterprise/contact-sales conversion pages, customer stories, templates and release notes.
- **It is large but well-maintained.** A sloppy site would make every metric fail and teach us nothing. On a mature site the interesting question is *which* problems survive at scale (duplicate templates, short titles, a missing title on a sales page), and that is exactly what a marketing manager would want to know.
- **It is publicly crawlable.** robots.txt allows the pages we audit, and the site serves real HTML, so all five metrics can be measured.

**Scoring formula:** weighted, so the metrics that matter most count more: Titles & meta 25 · Broken links 25 · Performance 20 · Headings 15 · Alt text 15 (see DECISIONS.md).

**How the audit was run:** through the app's own API (`POST /api/audits`, `max_pages=30`, `max_depth=3`) on 3 December 2026, from a home network in India. The tables below were generated from the stored audit by `python -m scripts.results_md 37121ca5c3dc`, so no numbers were typed by hand. The same report can be opened in the UI under **Audit history**.

## Audit summary (audit `37121ca5c3dc`, 2026-12-03T15:09:52+00:00 UTC)

> Notion scored 77.7/100 (good) across 30 analysed pages. The audit found 63 issues: 2 critical, 17 high, 24 medium and 20 low. Passing: Image Alt Text Coverage. The biggest drag on the score is Titles & Meta Descriptions. Start with “Broken internal link”. Fixing every simulated issue could raise the score to about 96.2/100 (+18.5) — a projection, not a measured result.

| | |
|---|---|
| URL audited | https://www.notion.com/ |
| Pages discovered | 459 |
| Pages crawled & analysed | 30 |
| Crawl errors | 0 |
| Crawl limits | 30 pages, depth 3 |
| Audit duration | 100.3 s |
| Issues | 63 |
| Severity | 2 critical · 17 high · 24 medium · 20 low |

## Overall SEO score: **77.7 / 100 — Good**

| Metric | Score /100 | Weight | Points | Pass rule | Result |
|---|---|---|---|---|---|
| Titles & Meta Descriptions | 43.3 | 25 | 10.82 / 25 | Fail | 12/30 titles and 14/30 meta descriptions pass |
| Broken Internal Links | 90.0 | 25 | 22.5 / 25 | Fail | 1 broken link found across 280 unique internal links |
| Page Load Performance | 80.8 | 20 | 16.16 / 20 | Fail | Average TTFB 690 ms · 17/30 pages fast |
| Heading Structure | 88.0 | 15 | 13.2 / 15 | Fail | 23/30 pages have a clean heading structure |
| Image Alt Text Coverage | 100.0 | 15 | 15 / 15 | Pass | 100.0% of content images have alt text (good) |

Formula: Σ metric score × weight / 100 (weights: Titles & Meta Descriptions 25, Broken Internal Links 25, Page Load Performance 20, Heading Structure 15, Image Alt Text Coverage 15).

## The five metrics in detail

### Titles & Meta Descriptions

**Titles passing:** 12/30 · **Meta descriptions passing:** 14/30 · **Missing titles:** 1 · **Missing descriptions:** 1 · **Duplicate titles:** 5 · **Duplicate descriptions:** 6

*Thresholds:* Title: present, 30–60 characters, not shared with another page; Meta description: present, 70–160 characters, not shared with another page; Pass rule (RSG): every crawled page meets both rules.  
*Scoring:* Score = (pages with a passing title + pages with a passing description) ÷ (2 × pages analysed) × 100.

| Page | Title (len) | Meta description (len) |
|---|---|---|
| `/` | A shared brain for your team and agents \| Notion (48) — duplicate | Notion is where your company’s knowledge and context lives so your team and agents can get… (109) — duplicate |
| `/product/all-features` | Notion (6) — duplicate | A tool that connects everyday work into one space. It gives you and your teams AI tools—se… (158) — duplicate |
| `/a-new-shape-for-work` | A new shape for work (20) | A tool that connects everyday work into one space. It gives you and your teams AI tools—se… (158) — duplicate |
| `/enterprise` | Notion for Enterprise (21) | Where enterprise teams plan, collaborate, and build faster together. (68) |
| `/releases` | What’s New – Notion (19) | Product improvements, updates, and fixes. (41) |
| `/customers` | Notion Customer Stories (23) | Discover stories, testimonials, and workflows from companies that use Notion to save time,… (136) |
| `/webinars` | Notion Webinars (15) | Notion hosts regular live webinars covering basics and advanced use-cases. Want to join? H… (124) |
| `/blog` | Tools & Craft – Notion Blog (27) | Visit the Notion blog to learn more about our thoughts on the future of work. (77) |
| `/product/demos` | Notion Demo Hub (15) | Take a self-guided tour of Notion's most popular use cases (58) |
| `/download` | Download Notion for desktop (27) | Fast and minimal. Work without distractions. (44) |
| `/contact-sales` | — (None) |  (None) |
| `/signup` | Notion (6) — duplicate | A collaborative AI workspace, built on your company context. Build and orchestrate agents … (157) — duplicate |
| `/login` | Notion (6) — duplicate | A collaborative AI workspace, built on your company context. Build and orchestrate agents … (157) — duplicate |
| `/customers/openai` | How OpenAI turns shared knowledge into faster workflows with Notion (67) | Notion is OpenAI’s “collective second brain,” uniting thousands of employees in one worksp… (195) |
| `/customers/ramp` | Ramp runs on Notion: How they built an AI operating system for work (67) | Ramp is one of the fastest growing companies of all time. Their teams move 3x faster on No… (158) |
| `/customers/cursor` | How the world's fastest-growing startup stays fast with Notion (62) | Cursor uses Notion as their central operating system to maintain velocity while scaling to… (237) |
| `/customers/clay` | Clay’s New Default: Workflows That Happen in the Background (59) | Clay’s New Default: how Clay uses Notion Custom Agents to turn company context into automa… (206) |
| `/customers/vercel` | How Vercel Uses Notion to Scale Launches Across the Company (59) | How Vercel scaled its launch process with Notion—turning a single “Launch Calendar” into a… (218) |
| `/customers/faire` | How Faire connected their work with AI so agents can deliver (60) | From AI-first to agent-ready: see how work happens >30% faster and saves 9 hours/week with… (167) |
| `/product` | A shared brain for your team and agents \| Notion (48) — duplicate | Notion is where your company’s knowledge and context lives so your team and agents can get… (109) — duplicate |
| `/product/ai` | Meet your AI team \| Notion (26) | One tool that does it all. Search, generate, analyze, and chat—right inside Notion. (83) |

9 other pages pass both rules.

### Broken Internal Links

**Internal links checked:** 280 · **Working (2xx):** 266 · **Redirects (3xx → OK):** 13 · **Broken (4xx / 5xx):** 1 · **Unverified (timeout / 429):** 0 · **Not checked (over limit):** 180

*Thresholds:* Pass rule (RSG): zero internal links return HTTP 4xx or 5xx; Redirects are reported but are not broken links; Timeouts and HTTP 429/503 are retried; if still failing they are 'unverified', not broken.  
*Scoring:* Score = 100 − 10 points per unique broken destination (minimum 0).

| Broken link | HTTP | Found on |
|---|---|---|
| `/help/category/ai-meeting-notes` | 404 | `/product/all-features` |

### Page Load Performance

**Average TTFB:** 690 ms · **Median TTFB:** 506 ms · **Average HTML response:** 749 ms · **Slowest page:** 3,415 ms · **Pages over threshold:** 13 · **Pages rated poor:** 1

*Thresholds:* TTFB: good ≤ 800 ms, needs improvement ≤ 1800 ms, poor above (Google's TTFB guidance); HTML response: good ≤ 1000 ms, needs improvement ≤ 2500 ms, poor above; Pass rule: no page rated poor and average TTFB ≤ 800 ms.  
*Scoring:* Each page earns 100 (good), 50 (needs improvement) or 0 (poor) for TTFB and for HTML response time; page points = the average of the two. Score = average over all measured pages.

| Slowest pages | TTFB | HTML response |
|---|---|---|
| `/webinars` | 2936 ms (poor) | 3415 ms |
| `/teams` | 1378 ms (needs improvement) | 1463 ms |
| `/customers` | 1207 ms (needs improvement) | 1392 ms |
| `/enterprise` | 1382 ms (needs improvement) | 1387 ms |
| `/releases` | 1159 ms (needs improvement) | 1289 ms |
| `/customers/figma` | 1150 ms (needs improvement) | 1156 ms |
| `/customers/faire` | 1114 ms (needs improvement) | 1117 ms |
| `/product/features` | 1031 ms (needs improvement) | 1040 ms |

### Image Alt Text Coverage

**Images found:** 726 · **Content images:** 372 · **Decorative (excluded):** 354 · **With alt text:** 372 · **Missing alt:** 0 · **Coverage:** 100.0%

*Thresholds:* Good: ≥ 95% coverage; Average: 80–95%; Poor: below 80%; Pass rule: site-wide coverage ≥ 95%; alt="" / role=presentation / aria-hidden images are treated as intentionally decorative.  
*Scoring:* Score = content images with alt text ÷ all content images × 100 (counted per page, as each page is a separate document). File-name-like alt text is flagged as a low-priority quality issue but still counts as covered.

### Heading Structure

**Pages passing:** 23/30 · **Missing H1:** 4 · **Multiple H1:** 1 · **Pages with skipped levels:** 4 · **Empty headings:** 1 · **Avg headings / page:** 27.6

*Thresholds:* Exactly one H1 per page (the page's main topic); No skipped levels (H2 → H4 is a skip); No empty headings; Pass rule: every page has one H1 and no skipped levels.  
*Scoring:* Each page starts at 100: −60 no H1, −30 multiple H1s, −20 skipped levels, −10 empty headings (min 0). Score = average page points.

| Page | H1 count | Skips | Empty |
|---|---|---|---|
| `/enterprise` | 2 | H1 → H3 | 0 |
| `/templates` | 0 | H2 → H5 | 0 |
| `/explore-consultants` | 1 | H1 → H5 | 0 |
| `/blog` | 1 | H1 → H3 | 1 |
| `/contact-sales` | 0 | — | 0 |
| `/signup` | 0 | — | 0 |
| `/login` | 0 | — | 0 |

## Detected issues (sorted by severity)

| ID | Severity | Problem | Page | Measured | Expected |
|---|---|---|---|---|---|
| TM-019 | critical | Missing page title | `/contact-sales` | no <title> tag | 30–60 characters, unique per page |
| BL-001 | critical | Broken internal link | `/product/all-features` | 404 | HTTP 200 (or a single redirect to a working page) |
| TM-001 | high | Duplicate page title | `/` | shared with 1 other page | A unique title on every page |
| TM-003 | high | Title is too short | `/product/all-features` | 6 characters | 30–60 characters, unique per page |
| TM-004 | high | Duplicate page title | `/product/all-features` | shared with 2 other pages | A unique title on every page |
| TM-008 | high | Title is too short | `/enterprise` | 21 characters | 30–60 characters, unique per page |
| TM-015 | high | Title is too short | `/product/demos` | 15 characters | 30–60 characters, unique per page |
| TM-017 | high | Title is too short | `/download` | 27 characters | 30–60 characters, unique per page |
| TM-020 | high | Missing meta description | `/contact-sales` | no meta description | 70–160 characters, unique per page |
| TM-021 | high | Title is too short | `/signup` | 6 characters | 30–60 characters, unique per page |
| TM-022 | high | Duplicate page title | `/signup` | shared with 2 other pages | A unique title on every page |
| TM-035 | high | Duplicate page title | `/product` | shared with 1 other page | A unique title on every page |
| TM-037 | high | Title is too short | `/product/ai` | 26 characters | 30–60 characters, unique per page |
| PF-001 | high | High time to first byte (TTFB) | `/enterprise` | 1,382 ms | ≤ 800 ms (poor above 1,800 ms) |
| PF-006 | high | High time to first byte (TTFB) | `/product/demos` | 911 ms | ≤ 800 ms (poor above 1,800 ms) |
| PF-007 | high | High time to first byte (TTFB) | `/signup` | 878 ms | ≤ 800 ms (poor above 1,800 ms) |
| PF-013 | high | High time to first byte (TTFB) | `/product/features` | 1,031 ms | ≤ 800 ms (poor above 1,800 ms) |
| HS-008 | high | Missing H1 heading | `/contact-sales` | 0 H1 headings | Exactly 1 H1 |
| HS-009 | high | Missing H1 heading | `/signup` | 0 H1 headings | Exactly 1 H1 |
| TM-002 | medium | Duplicate meta description | `/` | shared with 1 other page | A unique description on every page |
| TM-005 | medium | Duplicate meta description | `/product/all-features` | shared with 1 other page | A unique description on every page |
| TM-006 | medium | Title is too short | `/a-new-shape-for-work` | 20 characters | 30–60 characters, unique per page |
| TM-007 | medium | Duplicate meta description | `/a-new-shape-for-work` | shared with 1 other page | A unique description on every page |
| TM-010 | medium | Title is too short | `/releases` | 19 characters | 30–60 characters, unique per page |
| TM-012 | medium | Title is too short | `/customers` | 23 characters | 30–60 characters, unique per page |
| TM-013 | medium | Title is too short | `/webinars` | 15 characters | 30–60 characters, unique per page |
| TM-014 | medium | Title is too short | `/blog` | 27 characters | 30–60 characters, unique per page |
| TM-023 | medium | Duplicate meta description | `/signup` | shared with 1 other page | A unique description on every page |
| TM-024 | medium | Title is too short | `/login` | 6 characters | 30–60 characters, unique per page |
| TM-025 | medium | Duplicate page title | `/login` | shared with 2 other pages | A unique title on every page |
| TM-026 | medium | Duplicate meta description | `/login` | shared with 1 other page | A unique description on every page |
| TM-036 | medium | Duplicate meta description | `/product` | shared with 1 other page | A unique description on every page |
| PF-002 | medium | High time to first byte (TTFB) | `/teams` | 1,378 ms | ≤ 800 ms (poor above 1,800 ms) |
| PF-003 | medium | High time to first byte (TTFB) | `/releases` | 1,159 ms | ≤ 800 ms (poor above 1,800 ms) |
| PF-004 | medium | High time to first byte (TTFB) | `/customers` | 1,207 ms | ≤ 800 ms (poor above 1,800 ms) |
| PF-005 | medium | High time to first byte (TTFB) | `/webinars` | 2,936 ms | ≤ 800 ms (poor above 1,800 ms) |
| PF-008 | medium | High time to first byte (TTFB) | `/login` | 880 ms | ≤ 800 ms (poor above 1,800 ms) |
| PF-009 | medium | High time to first byte (TTFB) | `/customers/figma` | 1,150 ms | ≤ 800 ms (poor above 1,800 ms) |
| PF-010 | medium | High time to first byte (TTFB) | `/customers/ramp` | 977 ms | ≤ 800 ms (poor above 1,800 ms) |
| PF-011 | medium | High time to first byte (TTFB) | `/customers/cursor` | 867 ms | ≤ 800 ms (poor above 1,800 ms) |
| PF-012 | medium | High time to first byte (TTFB) | `/customers/faire` | 1,114 ms | ≤ 800 ms (poor above 1,800 ms) |
| HS-003 | medium | Missing H1 heading | `/templates` | 0 H1 headings | Exactly 1 H1 |
| HS-010 | medium | Missing H1 heading | `/login` | 0 H1 headings | Exactly 1 H1 |
| TM-009 | low | Meta description is too short | `/enterprise` | 68 characters | 70–160 characters, unique per page |
| TM-011 | low | Meta description is too short | `/releases` | 41 characters | 70–160 characters, unique per page |
| TM-016 | low | Meta description is too short | `/product/demos` | 58 characters | 70–160 characters, unique per page |
| TM-018 | low | Meta description is too short | `/download` | 44 characters | 70–160 characters, unique per page |
| TM-027 | low | Title is too long | `/customers/openai` | 67 characters | 30–60 characters, unique per page |
| TM-028 | low | Meta description is too long | `/customers/openai` | 195 characters | 70–160 characters, unique per page |
| TM-029 | low | Title is too long | `/customers/ramp` | 67 characters | 30–60 characters, unique per page |
| TM-030 | low | Title is too long | `/customers/cursor` | 62 characters | 30–60 characters, unique per page |
| TM-031 | low | Meta description is too long | `/customers/cursor` | 237 characters | 70–160 characters, unique per page |
| TM-032 | low | Meta description is too long | `/customers/clay` | 206 characters | 70–160 characters, unique per page |
| TM-033 | low | Meta description is too long | `/customers/vercel` | 218 characters | 70–160 characters, unique per page |
| TM-034 | low | Meta description is too long | `/customers/faire` | 167 characters | 70–160 characters, unique per page |
| AT-001 | low | Unhelpful alt text | `/startups` | 2 images | Alt text that describes the image's content or purpose |
| AT-002 | low | Unhelpful alt text | `/help` | 8 images | Alt text that describes the image's content or purpose |
| HS-001 | low | Multiple H1 headings | `/enterprise` | 2 H1 headings | Exactly 1 H1 |
| HS-002 | low | Heading levels skipped | `/enterprise` | H1 → H3 | Levels increase one step at a time (H1 → H2 → H3) |
| HS-004 | low | Heading levels skipped | `/templates` | H2 → H5 | Levels increase one step at a time (H1 → H2 → H3) |
| HS-005 | low | Heading levels skipped | `/explore-consultants` | H1 → H5 | Levels increase one step at a time (H1 → H2 → H3) |
| HS-006 | low | Heading levels skipped | `/blog` | H1 → H3 | Levels increase one step at a time (H1 → H2 → H3) |
| HS-007 | low | Empty heading | `/blog` | 1 heading | Every heading contains text |

## AI recommendations (examples, with before → after)

AI: 24 issues got AI-written fixes (gemini-3.5-flash-lite); 39 used rule-based fixes. Proposals are checked by code (✓ = passes the rule).

**TM-001 — Duplicate page title** on `/` (high)  
Before: “A shared brain for your team and agents \| Notion” (shared with 1 other page)  
After (AI proposal): “Notion \| Your Connected Workspace for Teams” — ✓ 43 characters (rule: 30–60)  
Why: The homepage currently shares the exact same title as https://www.notion.com/product, creating duplicate title issues.

**TM-002 — Duplicate meta description** on `/` (medium)  
Before: “Notion is where your company’s knowledge and context lives so your team and agents can get more done, faster.” (shared with 1 other page)  
After (AI proposal): “Discover Notion, the shared brain for your team and agents. Unify knowledge, context, and collaboration in one connected workspace. Explore Notion today.” — ✓ 153 characters (rule: 70–160)  
Why: The current meta description is shared with another page, which misses the opportunity to tailor the homepage's search snippet to its specific 'shared brain' focus.

**TM-003 — Title is too short** on `/product/all-features` (high)  
Before: “Notion” (6 characters)  
After (AI proposal): “Explore All Features and Workspace Tools \| Notion” — ✓ 49 characters (rule: 30–60)  
Why: The current title is only 6 characters ('Notion'), which is far too short to describe an expansive feature list.

**TM-004 — Duplicate page title** on `/product/all-features` (high)  
Before: “Notion” (shared with 2 other pages)  
After (AI proposal): “All Features & Capabilities \| Notion” — ✓ 36 characters (rule: 30–60)  
Why: This page currently shares the generic title 'Notion' with signup and login pages, which does not reflect its content about features and AI tools.

**TM-005 — Duplicate meta description** on `/product/all-features` (medium)  
Before: “A tool that connects everyday work into one space. It gives you and your teams AI tools—search, writing, note-taking—inside an all-in-one, flexible workspace.” (shared with 1 other page)  
After (AI proposal): “Explore everything Notion can do. Connect everyday work, AI search, and flexible workspace tools into one unified hub. View all features.” — ✓ 137 characters (rule: 70–160)  
Why: This page lists everything Notion can do, yet shares a meta description with another URL, failing to highlight its unique feature-directory purpose.

**TM-006 — Title is too short** on `/a-new-shape-for-work` (medium)  
Before: “A new shape for work” (20 characters)  
After (AI proposal): “A New Shape for Work \| Flexible Workspace Solutions” — ✓ 51 characters (rule: 30–60)  
Why: At only 20 characters, the current title 'A new shape for work' is too short and lacks contextual brand or topic modifiers for search engines.

**TM-007 — Duplicate meta description** on `/a-new-shape-for-work` (medium)  
Before: “A tool that connects everyday work into one space. It gives you and your teams AI tools—search, writing, note-taking—inside an all-in-one, flexible workspace.” (shared with 1 other page)  
After (AI proposal): “Discover a new shape for work with Notion. Connect tasks, notes, and AI tools into a single flexible workspace for your team. Learn more.” — ✓ 137 characters (rule: 70–160)  
Why: This page currently shares its meta description with the all-features page, despite having its own distinct conceptual focus.

**TM-008 — Title is too short** on `/enterprise` (high)  
Before: “Notion for Enterprise” (21 characters)  
After (AI proposal): “Notion for Enterprise \| Secure Collaboration at Scale” — ✓ 53 characters (rule: 30–60)  
Why: The current title 'Notion for Enterprise' is only 21 characters long, leaving unused space for relevant keywords.

## Final prioritised action plan

### Fix immediately

1. **Broken internal link** (critical, Broken Internal Links) — Update or remove the broken internal link pointing to the missing AI meeting notes help page. *Impact: +2.5 overall points when fixed (simulated).*
2. **Missing page title** (critical, Titles & Meta Descriptions) — Add a unique and descriptive page title tag to the Contact Sales page. *Impact: +0.4 overall points when fixed (simulated).*

### Fix this week

3. **Title is too short (12 pages)** (high, Titles & Meta Descriptions) — Expand the title so it describes the page and its benefit (30–60 characters). *Impact: +3.7 overall points if all 12 are fixed (simulated).*
4. **Missing H1 heading (4 pages)** (high, Heading Structure) — Add one H1 heading that states the page's main topic. *Impact: +1.2 overall points if all 4 are fixed (simulated).*
5. **Duplicate page title (5 pages)** (high, Titles & Meta Descriptions) — Give each page sharing this title its own unique title. *Impact: +0.8 overall points if all 5 are fixed (simulated).*
6. **Missing meta description** (high, Titles & Meta Descriptions) — Add a unique meta description to the contact sales page summarizing enterprise features and inviting visitors to reach out. *Impact: +0.4 overall points when fixed (simulated).*
7. **High time to first byte (TTFB) (13 pages)** (high, Page Load Performance) — Reduce server response time for this page (ask your developer / hosting provider). *Impact: Not simulated in the score (re-measure after the change).*

### Plan for improvement

8. **Duplicate meta description (6 pages)** (medium, Titles & Meta Descriptions) — Write a unique meta description for each page sharing this one. *Impact: +2.5 overall points if all 6 are fixed (simulated).*
9. **Meta description is too long (5 pages)** (low, Titles & Meta Descriptions) — Trim the meta description to 160 characters or fewer. *Impact: +2.1 overall points if all 5 are fixed (simulated).*
10. **Meta description is too short (4 pages)** (low, Titles & Meta Descriptions) — Expand the meta description to 70–160 characters with a clear benefit. *Impact: +1.7 overall points if all 4 are fixed (simulated).*
11. **Title is too long (3 pages)** (low, Titles & Meta Descriptions) — Shorten the title to 60 characters or fewer, keeping the key words at the start. *Impact: +1.2 overall points if all 3 are fixed (simulated).*
12. **Heading levels skipped (4 pages)** (low, Heading Structure) — Re-level the headings so they go down one step at a time. *Impact: +0.4 overall points if all 4 are fixed (simulated).*
13. **Multiple H1 headings** (low, Heading Structure) — Keep one H1 and change the others to H2. *Impact: +0.1 overall points when fixed (simulated).*
14. **Unhelpful alt text (2 pages)** (low, Image Alt Text Coverage) — Replace file-name or generic alt text with real descriptions. *Impact: Quality improvement (no score change).*
15. **Empty heading** (low, Heading Structure) — Remove empty headings or put real text in them. *Impact: Quality improvement (no score change).*

## Current vs projected score

Current (measured): **77.7** → projected if every simulated fix is applied: **96.2** (+18.5). *Projected score – simulation based on proposed fixes.* Performance issues are not simulated: we cannot know the response time after a server change. Re-run the audit after deploying fixes to get the real score.


## Independent verification of the two critical findings

Both critical findings were checked outside the app with `curl`, using a normal browser user-agent:
- `curl -s https://www.notion.com/contact-sales | grep -c '<title'` → `0`. The server-rendered HTML really has no `<title>`. The app reports "title only set by JavaScript" as a *possible*, unverified reason, which is the honest framing.
- `curl -o /dev/null -w '%{http_code}' https://www.notion.com/help/category/ai-meeting-notes` → `404`. The link (text "Video meeting join" on `/product/all-features`) is genuinely broken.

## Limits of this result (read before quoting numbers)

- **Coverage:** 30 of 459 discovered pages were audited (our page limit). 460 unique internal links were found: 280 were verified (30 through the crawl itself, 250 by extra requests) and 180 were over the link-check limit (`MAX_LINK_CHECKS=250`). "1 broken link" therefore applies to the 280 checked links only.
- **Performance** is one server-response measurement per page from one location. It is not a Core Web Vitals assessment.
- **AI text varies between runs.** Measurements and scores are deterministic for the same HTML, but the live site changes over time.
