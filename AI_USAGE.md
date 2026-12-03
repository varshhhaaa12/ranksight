# AI_USAGE

## Tools used and for what
- **Claude Code (Claude Opus)** in VS Code: planned the architecture, wrote most of the backend, frontend and tests, ran real audits and tests, and drafted these documents. I reviewed the output, asked for changes and checked results against the live sites.
- **Gemini API (gemini-3.8-flash, falling back to 3.5-flash-lite / 3.5-flash)** *inside the product*: writes the fix text, rewritten titles/descriptions/alt texts and H1 proposals for verified issues. It never sets scores, measurements or severity.

## Cases where the AI was wrong or gave a poor answer, and how they were caught
1. **Severity inflation (assistant-written rule).** The first severity rule treated "linked from most pages" as a key page. On notion.com *all 12* crawled pages qualified (they were all reached through the main navigation), and a 6-character title was rated **CRITICAL**: 10 of 24 issues were critical. **Caught** by reading the per-issue `severity_reason` output of a real run. **Fixed** by dropping the navigation rule and adding a maximum severity per issue type; a test now covers the caps.
2. **SSRF check silently skipped (assistant-written code).** `UnsafeURL` subclasses `ValueError`, and the "raw IP address" check raised it *inside* a `try/except ValueError`, so the error was swallowed. `https://192.168.1.1` was then rejected only by luck, with the wrong message ("not a valid domain"). **Caught** by sending bad URLs to the running API with curl and reading the messages. **Fixed**, with a test for raw/private IPs.
3. **Page analysed twice (assistant-written crawler).** `/moved` redirects to `/about`; both were fetched in the same parallel batch, so `/about` was counted twice. **Caught** by the test `test_no_duplicate_pages` (it found 4 pages instead of 3).
4. **Gemini output too page-specific for a group.** The action "Title is too short (4 pages)" showed Gemini's fix for one page ("Expand the title for https://cal.com/apps"). **Caught** by looking at the Action plan screenshot. Grouped actions now use the generic rule-based fix; per-page AI fixes stay in the issue view.
5. **Gemini availability.** The free tier returned HTTP 503 for whole batches, so the *most severe* issues ended up with rule-based fixes. Fixed with a same-model retry and a second pass for failed batches; on the final notion.com run all 24 requested fixes were AI-written.

## One part checked without AI, and why
The **critical findings in RESULTS.md** were checked outside the app with plain `curl` (missing `<title>` on `/contact-sales`, 404 on `/help/category/ai-meeting-notes`), because the app and the AI that wrote it should not be the only witnesses to their own correctness.
**Student to complete:** describe the part *you* wrote or verified by hand, e.g. checking the scoring formula on paper with the numbers in `tests/test_scoring_severity.py`, before submitting.

## With one more day
- Take 3 timing samples per page and add CrUX real-user data; show the variance.
- Let the user mark their own key pages (affects severity) and choose metric weights in the UI.
- Replace polling with Server-Sent Events and add a persistent job queue.
- Add an "AI search readiness" view (structured data, llms.txt, content visible without JavaScript).
