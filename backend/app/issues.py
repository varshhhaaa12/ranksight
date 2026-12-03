"""The issue model and the catalog of every problem type the audit can report.

For each problem type the catalog holds human-written text: what it means, the verified cause
(something our crawler actually observed), possible underlying reasons (clearly labelled as
"possible", never stated as fact), and the SEO / user-experience impact.

Keeping this text in code (not in the LLM) means every issue is explained even when AI is off.
"""
from dataclasses import asdict, dataclass, field

METRICS = {
    "title_meta": "Titles & Meta Descriptions",
    "broken_links": "Broken Internal Links",
    "performance": "Page Load Performance",
    "alt_text": "Image Alt Text Coverage",
    "headings": "Heading Structure",
}


@dataclass
class Issue:
    id: str
    key: str                 # stable id used to compare two audits of the same site
    metric: str
    type: str
    title: str
    description: str
    page_url: str
    element: str
    snippet: str
    measured: str
    expected: str
    root_cause: dict          # {"verified": str, "possible": [str]}
    impact: dict              # {"seo": str, "ux": str}
    evidence: list[dict]      # [{"label": ..., "value": ...}]
    severity: str = "low"
    severity_reason: str = ""
    affects_score: bool = True
    projectable: bool = True  # can the projection simulate this being fixed?
    pages_affected: int = 1
    extra: dict = field(default_factory=dict)        # raw facts for AI + before/after
    score_gain: float = 0.0                           # overall points regained if fixed (filled by scoring)
    recommendation: dict | None = None

    def to_dict(self) -> dict:
        return asdict(self)


# type -> catalog entry. "possible" causes are shown under "Possible reasons (not verified)".
CATALOG: dict[str, dict] = {
    "title_missing": {
        "title": "Missing page title",
        "description": "The page has no <title> tag, so search engines have no author-written headline for it.",
        "verified": "The HTML returned by the server contains no <title> element.",
        "possible": ["The page template does not output a title", "The title is only set by JavaScript after the page loads"],
        "seo": "Search engines must invent a headline for the result, often from random page text; the page is much harder to rank for its topic.",
        "ux": "Browser tabs and bookmarks show the bare URL instead of a readable name.",
    },
    "title_short": {
        "title": "Title is too short",
        "description": "The title is shorter than 30 characters, so it wastes space that could describe the page and its value.",
        "verified": "The <title> text is {measured}, below the 30-character minimum.",
        "possible": ["A generic template title (e.g. just the brand name) is used", "The title was written for the browser tab rather than for search"],
        "seo": "Short titles carry fewer relevant keywords, giving search engines less to match against queries.",
        "ux": "Searchers see little reason to choose this result over a competitor's.",
    },
    "title_long": {
        "title": "Title is too long",
        "description": "The title is longer than 60 characters and is likely to be cut off (…) in search results.",
        "verified": "The <title> text is {measured}, above the 60-character maximum.",
        "possible": ["Brand name and taglines are appended to every title", "Several keywords were packed into one title"],
        "seo": "The truncated part is not shown, so key words at the end may be lost to searchers.",
        "ux": "A cut-off headline looks unfinished and may hide the most important words.",
    },
    "title_duplicate": {
        "title": "Duplicate page title",
        "description": "Several pages share exactly the same title, so search engines cannot tell them apart.",
        "verified": "The same title text was found on {pages} crawled pages.",
        "possible": ["A site-wide default title is used when a page has none of its own", "Pages were cloned from a template and never renamed"],
        "seo": "Pages compete with each other for the same searches (keyword cannibalisation) and may be treated as near-duplicates.",
        "ux": "Searchers and tab users cannot distinguish between the pages.",
    },
    "meta_missing": {
        "title": "Missing meta description",
        "description": "The page has no meta description, so search engines will pick their own snippet text.",
        "verified": "No <meta name=\"description\"> element was found in the page HTML.",
        "possible": ["The CMS field for the description was left empty", "The template does not output the tag for this page type"],
        "seo": "You lose control of the sales message shown under your result; auto-generated snippets are often less persuasive.",
        "ux": "Searchers get a less clear preview of what the page offers.",
    },
    "meta_short": {
        "title": "Meta description is too short",
        "description": "The description is shorter than 70 characters, leaving most of the snippet space unused.",
        "verified": "The meta description is {measured}, below the 70-character minimum.",
        "possible": ["A placeholder or tagline was used instead of a real summary"],
        "seo": "Search engines often replace very short descriptions with their own text.",
        "ux": "A thin preview gives searchers little reason to click.",
    },
    "meta_long": {
        "title": "Meta description is too long",
        "description": "The description is longer than 160 characters and is likely to be truncated in results.",
        "verified": "The meta description is {measured}, above the 160-character maximum.",
        "possible": ["Body copy was pasted into the description field"],
        "seo": "The end of the message (often the call to action) is cut off.",
        "ux": "Searchers see an incomplete sentence.",
    },
    "meta_duplicate": {
        "title": "Duplicate meta description",
        "description": "Several pages use the identical meta description.",
        "verified": "The same meta description text was found on {pages} crawled pages.",
        "possible": ["A site-wide default description is applied to pages without their own"],
        "seo": "Search engines may ignore duplicated descriptions and generate their own snippets.",
        "ux": "Different pages look identical in search results.",
    },
    "broken_link": {
        "title": "Broken internal link",
        "description": "A link on your site points to one of your own pages that returns an error.",
        "verified": "Requesting the link target returned HTTP {measured}.",
        "possible": ["The destination page was deleted or renamed without a redirect", "The link contains a typo", "A server-side error on the destination page (for 5xx statuses)"],
        "seo": "Search engine crawlers hit a dead end and waste crawl budget; link value does not reach a real page.",
        "ux": "Visitors who click the link hit an error page and may leave the site.",
    },
    "slow_response": {
        "title": "Slow server response",
        "description": "This page's HTML took a long time to arrive from the server.",
        "verified": "Measured total HTML response time was {measured} (single measurement from the audit server).",
        "possible": ["Slow server-side rendering or database queries", "No caching / CDN for HTML", "Geographic distance between the server and the audit location", "Temporary server load during the audit"],
        "seo": "Slow responses delay every other loading step and can hurt Core Web Vitals such as Largest Contentful Paint.",
        "ux": "Visitors stare at a blank screen longer; slower pages typically see more people leave.",
    },
    "slow_ttfb": {
        "title": "High time to first byte (TTFB)",
        "description": "The server took a long time before it started sending the page.",
        "verified": "Measured time to first byte was {measured} (single measurement from the audit server).",
        "possible": ["Slow back-end processing before the response starts", "No edge caching for HTML", "Network latency from the audit location"],
        "seo": "High TTFB pushes back every loading milestone, including Largest Contentful Paint.",
        "ux": "The browser shows nothing until the first byte arrives.",
    },
    "alt_missing": {
        "title": "Images missing alt text",
        "description": "Content images on this page have no alt attribute, so screen readers and search engines cannot understand them.",
        "verified": "{measured} on this page have no alt attribute at all.",
        "possible": ["Images were added through a CMS field without an alt text input", "Developers omitted the attribute in the component"],
        "seo": "Image search cannot understand these images, and the page loses relevant text signals.",
        "ux": "Visually impaired visitors using screen readers miss the information the images carry (an accessibility problem).",
    },
    "alt_poor": {
        "title": "Unhelpful alt text",
        "description": "Some alt texts are file names or generic words like 'image', which describe nothing.",
        "verified": "{measured} have alt text that looks like a file name or a generic placeholder.",
        "possible": ["The CMS auto-filled alt text from the file name"],
        "seo": "Alt text that does not describe the image gives no useful signal.",
        "ux": "Screen-reader users hear meaningless words such as 'IMG 2041 png'.",
    },
    "h1_missing": {
        "title": "Missing H1 heading",
        "description": "The page has no main (H1) heading that states what the page is about.",
        "verified": "No <h1> element exists in the page HTML.",
        "possible": ["The visual headline is styled text (div/span) instead of an H1", "The H1 is inserted by JavaScript after load"],
        "seo": "Search engines lose the clearest on-page statement of the page's topic.",
        "ux": "Screen-reader users who jump to the main heading find nothing.",
    },
    "h1_multiple": {
        "title": "Multiple H1 headings",
        "description": "The page has more than one H1, so there is no single clear main topic.",
        "verified": "{measured} were found on the page.",
        "possible": ["Logo or section titles are marked up as H1", "Several components each output their own H1"],
        "seo": "Mixed signals about which topic is the page's main subject.",
        "ux": "The document outline is confusing for assistive technology.",
    },
    "h1_empty": {
        "title": "Empty heading",
        "description": "A heading element exists but contains no text.",
        "verified": "{measured} contain no readable text.",
        "possible": ["Headings wrap only an image or icon", "Content failed to render into the heading"],
        "seo": "Empty headings add structure with no meaning.",
        "ux": "Screen readers announce a heading with nothing in it.",
    },
    "heading_skip": {
        "title": "Heading levels skipped",
        "description": "The heading outline jumps levels (for example H2 straight to H4), breaking the logical structure.",
        "verified": "The heading sequence jumps {measured}.",
        "possible": ["Heading tags were chosen for their visual size rather than their structure"],
        "seo": "A broken outline makes the content hierarchy harder for search engines to interpret.",
        "ux": "Screen-reader users navigating by headings may think content is missing.",
    },
}


def make_issue(*, id: str, metric: str, type: str, page_url: str, element: str, snippet: str,
               measured: str, expected: str, evidence: list[dict], extra: dict | None = None,
               pages: int = 1, affects_score: bool = True, projectable: bool = True, key_suffix: str = "") -> Issue:
    c = CATALOG[type]
    fmt = {"measured": measured, "pages": pages}
    from .urls import dedupe_key
    return Issue(
        id=id, key=f"{type}|{dedupe_key(page_url)}|{key_suffix}", metric=metric, type=type,
        title=c["title"], description=c["description"], page_url=page_url, element=element,
        snippet=snippet, measured=measured, expected=expected,
        root_cause={"verified": c["verified"].format(**fmt), "possible": c["possible"]},
        impact={"seo": c["seo"], "ux": c["ux"]}, evidence=evidence, extra=extra or {},
        pages_affected=pages, affects_score=affects_score, projectable=projectable,
    )
