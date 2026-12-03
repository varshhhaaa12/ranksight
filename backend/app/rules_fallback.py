"""Rule-based recommendations: used when AI is off, fails, or for issues outside the AI budget.
Where a correction can be computed with certainty (heading outline, verified replacement link),
we compute it here, deterministically."""


def corrected_outline(outline: list[dict]) -> list[dict]:
    """Fix skipped levels and extra H1s without changing text: each heading may go at most one
    level deeper than the one before it; only the first H1 stays H1."""
    out, prev, seen_h1 = [], 0, False
    for h in outline:
        lvl = h["level"]
        if lvl == 1:
            lvl = 2 if seen_h1 else 1
            seen_h1 = True
        lvl = min(lvl, prev + 1) if prev else lvl
        out.append({"level": lvl, "text": h["text"]})
        prev = lvl
    return out


GUIDE = {
    "title_missing": ("Add a unique, descriptive <title> to this page.",
                      ["Open the page in your CMS or template", "Write a 30–60 character title: main topic first, brand last",
                       "Add it inside <head> as <title>…</title>", "Re-run the audit to confirm"]),
    "title_short": ("Expand the title so it describes the page and its benefit (30–60 characters).",
                    ["Start with the page's main topic or keyword", "Add a benefit or qualifier", "End with the brand name if space allows"]),
    "title_long": ("Shorten the title to 60 characters or fewer, keeping the key words at the start.",
                   ["Move the most important words to the front", "Remove repeated brand names or filler words", "Check the length is 30–60 characters"]),
    "title_duplicate": ("Give each page sharing this title its own unique title.",
                        ["List the pages that share the title (see evidence)", "Describe what is different about each page", "Update each title in the CMS"]),
    "meta_missing": ("Write a meta description (70–160 characters) that summarises the page and invites the click.",
                     ["Summarise the page's value in one or two sentences", "Include the main topic naturally", "End with a soft call to action",
                      'Add <meta name="description" content="…"> inside <head>']),
    "meta_short": ("Expand the meta description to 70–160 characters with a clear benefit.",
                   ["Keep the existing message", "Add what the visitor gets and why it matters", "Check the length"]),
    "meta_long": ("Trim the meta description to 160 characters or fewer.",
                  ["Keep the core message in the first 120 characters", "Remove secondary details", "Check the length"]),
    "meta_duplicate": ("Write a unique meta description for each page sharing this one.",
                       ["List the pages sharing the description", "Write one specific summary per page"]),
    "broken_link": ("Fix or remove the broken link.",
                    ["Find the link on the source page(s) listed in the evidence", "Point it to the correct live page, or remove it",
                     "If the old page moved, add a 301 redirect from the old URL", "Re-run the audit to confirm zero broken links"]),
    "slow_ttfb": ("Reduce server response time for this page (ask your developer / hosting provider).",
                  ["Check server and database load for this route", "Enable full-page or edge (CDN) caching for HTML",
                   "Re-measure with PageSpeed Insights or a real-user monitoring tool"]),
    "slow_response": ("Reduce how long the HTML takes to download.",
                      ["Enable compression (gzip/brotli)", "Cache the page at a CDN", "Reduce inline scripts and HTML size"]),
    "alt_missing": ("Add descriptive alt text to every content image on this page.",
                    ["Open each image listed in the evidence", "Describe what the image shows or does, in under ~125 characters",
                     'Use alt="" only for purely decorative images', "Re-run the audit"]),
    "alt_poor": ("Replace file-name or generic alt text with real descriptions.",
                 ["Look at each listed image", "Write what it shows and why it is on the page"]),
    "h1_missing": ("Add one H1 heading that states the page's main topic.",
                   ["Find the visual headline of the page", "Mark it up as <h1> (it can keep its styling)", "Make sure it is the only H1"]),
    "h1_multiple": ("Keep one H1 and change the others to H2.",
                    ["Decide which heading is the page's main topic", "Change the other H1 elements to H2 (styling can stay the same)"]),
    "heading_skip": ("Re-level the headings so they go down one step at a time.",
                     ["Compare the current and corrected outline", "Change the tag levels; keep the text and styling"]),
    "h1_empty": ("Remove empty headings or put real text in them.",
                 ["Find the empty heading elements", "Add text, or change them to non-heading elements"]),
}


def rule_recommendation(issue: dict) -> dict:
    solution, steps = GUIDE[issue["type"]]
    proposed = None
    x = issue.get("extra", {})
    if issue["type"] in ("heading_skip", "h1_multiple") and x.get("outline"):
        proposed = {"kind": "headings", "value": corrected_outline(x["outline"])}
    elif issue["type"] == "broken_link" and x.get("candidates"):
        proposed = {"kind": "link", "value": x["candidates"][0],
                    "note": "Closest-matching page that returned HTTP 200 during this crawl — confirm it is the right destination."}
    return {
        "source": "rules", "model": None, "solution": solution,
        "why": issue["root_cause"]["verified"], "steps": steps, "proposed": proposed,
        "benefit_seo": issue["impact"]["seo"], "benefit_ux": issue["impact"]["ux"],
        "assumptions": "Standard best-practice fix; the exact wording/content should be written by someone who knows the page.",
        "check": None,
    }
