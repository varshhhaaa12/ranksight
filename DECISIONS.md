# DECISIONS

## Assumptions (and why)
- **Website choice:** the brief does not name a site, so I chose notion.com: a real product site with varied page types (home, pricing, sales, templates, releases).
- **"Page" = an internal HTML page that answers 200**, reached from the home page within `MAX_DEPTH` (3) and `MAX_PAGES` (30, up to 100). This keeps an audit to about 2 minutes and polite to the site. Coverage ("30 of 465 discovered") is always shown.
- **www and non-www are one site.** If the home page redirects to another host (notion.so → notion.com), we follow it and audit that host.
- **Broken = HTTP 4xx/5xx after confirmation.** HEAD errors are re-checked with GET; 429/502/503/504 and timeouts are retried and, if still failing, reported as *unverified*, not broken. Redirects are reported separately and are not broken.
- **The three chosen metrics:** page response performance (speed loses visitors), alt-text coverage (accessibility + image search) and heading structure (topic clarity for search engines and AI assistants). Each has written thresholds in the UI.
- **Performance = TTFB + HTML download**, with good ≤ 800 ms TTFB (Google's guidance) and ≤ 1 s HTML. It is labelled as *not* Core Web Vitals. PageSpeed is optional and never scored, because it exists for one page only.
- **Decorative images** (`alt=""`, `role="presentation"`, `aria-hidden`, 1×1 pixels) are excluded from alt coverage. File-name alt text counts as covered but is flagged LOW.
- **One H1 per page** is our best-practice rule, although HTML5 allows several. A page loses 60 points for no H1, 30 for multiple H1s, 20 for skipped levels and 10 for empty headings.
- **Weighted, not equal:** titles & meta 25 and broken links 25 (RSG-mandatory, and what visitors and Google hit first), performance 20, headings 15, alt text 15. With equal weights, an alt-text gap cost as much as a broken product link. A metric that cannot be measured scores 0 and the score is marked *incomplete*: missing data is never rewarded.
- **Severity is rules, not AI**: a base level per type, +1 on key pages (home or URLs containing pricing/product/contact…), +1 if site-wide, then a cap per type (a short title can never be "critical").

## Unclear or missing in the brief, and how I resolved it
| Ambiguity | Resolution |
|---|---|
| "Top 5 SEO metrics": per page or site-wide? | Both: page-level rows plus one site-level score/pass for each metric |
| How to turn pass rules into a score | Title/meta = share of passing checks; broken links = 100 − 10 per unique broken target; others documented per metric |
| Is the "overall score" pass/fail or 0–100? | 0–100 with bands (Excellent ≥ 90, Good ≥ 75, Needs improvement ≥ 50, Poor) |
| "Action list a marketer could act on this week" vs. detailed fixes | Both: per-issue fixes, plus a grouped plan in three urgency buckets |
| What if the LLM is down or wrong? | The audit never depends on it: rule-based fallback, code-validated proposals |
| Can a projected score be shown? | Yes, but labelled as a simulation; performance fixes are not simulated |
| Duplicate titles across pages: one issue or many? | One issue per affected page (so each page gets its own rewrite), merged into one action in the plan
The brief gives pass rules for two metrics, so each metric shows "Pass/Fail" by its rule, while the 0–100 score is graded so the overall score can show partial progress. |

## Three choices I would most want to revisit
1. **Severity based on URL keywords.** "pricing/product/contact" in the path is a crude proxy for business value. Real traffic data (Search Console) or a user-marked list of key pages would be better.
2. **One timing sample per page from one location.** Response times vary; three samples and a median, or real-user data (CrUX), would make Metric 3 much more robust.
3. **In-process background jobs + polling.** Simple to explain, but a restart loses running audits. A small job queue and Server-Sent Events would be the production design.
