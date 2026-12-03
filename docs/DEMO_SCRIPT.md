# Demo video script (target: about 4 minutes)

**Before recording:** `uvicorn backend.app.main:app --port 8000` is running, `.env` has a Gemini key, the browser is at http://localhost:8000 at 1440 px wide with the zoom at 100%. Have one finished notion.com audit in history (for the comparison and as a backup if the live crawl is slow).

| Time | Screen | Action | Say (voice-over) |
|---|---|---|---|
| 0:00 | Landing | Show the hero, "How an audit works" and the five metric cards | "RankSight audits a product website's SEO for a marketing team. Facts come from the crawler; AI only writes fixes, and code checks them." |
| 0:20 | Landing | Type `notion.com`, pages 30, depth 3 → **Start SEO audit**. (Optional: first try `http://localhost` to show the safety error.) | "The URL is validated and DNS-checked; private addresses are blocked to prevent SSRF." |
| 0:35 | Live pipeline | Let it run: stages ticking, counters, crawl feed with status codes and ms, activity log | "Twelve stages. It reads robots.txt, crawls breadth-first a few pages at a time, times every response, then verifies every internal link: 404 is broken, a 503 is retried, not guessed." |
| 1:30 | Dashboard | Score gauge, severity donut, five metric cards, score contribution | "77.7 out of 100, calculated by code. Important metrics weigh more: titles and broken links 25 points each, alt text only 15. Titles and meta descriptions cost the most." |
| 1:50 | Metric → Titles & Meta | Length strip chart, page table | "Every dot is a page; green is the 30–60 character rule from the brief." |
| 2:05 | Metric → Broken links | The 404 row | "One verified broken link, with the page it was found on." |
| 2:15 | Issues → critical "Missing page title" on /contact-sales | Detected condition, verified vs. possible cause, **Why CRITICAL?**, evidence | "The verified cause is what we observed; 'set by JavaScript' is only a possible reason and is labelled that way. It is critical because it is a conversion page." |
| 2:45 | Issues → a "Title is too short" issue | AI solution with steps, **Before/After** with the Google-style preview, the ✓ 30–60 check, expected impact | "Gemini proposed this title; our code verified it is within the limit before showing it. It is a suggestion. Nothing on the site changes." |
| 3:15 | Projection | Click "Critical + high", then "All" | "The same scoring engine re-runs with these issues assumed fixed: a simulation, clearly labelled. Speed fixes are not simulated." |
| 3:35 | Action plan | Three columns | "Fix immediately, this week, and plan, ordered by severity and score gain." |
| 3:50 | Report | Scroll the 13 sections, click **Export PDF** and **JSON** | "Everything as a report a manager can read, or JSON for other tools." |
| 4:05 | History | Tick two notion.com audits → Compare | "Re-audit after fixing, and see what was really resolved." |
