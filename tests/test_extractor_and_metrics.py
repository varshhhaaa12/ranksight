from backend.app.analyzers import alt_text, headings, title_meta
from backend.app.analyzers.base import AuditContext
from backend.app.crawler import CrawlResult, FetchedPage
from backend.app.extractor import parse_page


def ctx_for(pages: dict[str, str]) -> AuditContext:
    cr = CrawlResult(start_url="https://acme-shop.com/", host="acme-shop.com")
    for n, (url, html) in enumerate(pages.items()):
        cr.pages.append(FetchedPage(url=url, final_url=url, depth=min(n, 1), status=200, ttfb_ms=100, total_ms=150,
                                    data=parse_page(html, url)))
    return AuditContext(crawl=cr)


def test_title_and_meta_extraction():
    d = parse_page('<html><head><title>  Hello   World </title><meta name="Description" content="Nice page"></head></html>', "https://a.com/")
    assert d.title == "Hello World" and d.meta_description == "Nice page"
    assert d.title_count == 1 and d.meta_count == 1


def test_malformed_html_does_not_crash():
    d = parse_page("<html><head><title>Broken</title><body><h1>Hi<h2>there</h1><div><img src=x.png><a href='/p'>p", "https://a.com/")
    assert d.title == "Broken" and any(h.level == 1 for h in d.headings)
    assert len(d.images) == 1 and d.images[0].alt is None
    assert d.links[0].url == "https://a.com/p"


def test_title_meta_rules_and_duplicates():
    ok_title, ok_meta = "A" * 40, "B" * 100
    ctx = ctx_for({
        "https://acme-shop.com/": f"<title>{ok_title}</title><meta name=description content='{ok_meta}'>",
        "https://acme-shop.com/a": f"<title>{ok_title}</title>",                    # duplicate title, no meta
        "https://acme-shop.com/b": "<title>Short</title><meta name=description content='tiny'>",
    })
    metric, issues = title_meta.analyze(ctx)
    types = sorted(i.type for i in issues)
    assert types == ["meta_missing", "meta_short", "title_duplicate", "title_duplicate", "title_short"]
    assert metric["passed"] is False
    short = next(i for i in issues if i.type == "title_short")
    assert short.measured == "5 characters" and "30" in short.expected


def test_alt_text_coverage_excludes_decorative():
    ctx = ctx_for({"https://acme-shop.com/": '<img src="a.png" alt="A red mug"><img src="b.png"><img src="c.png" alt="">'
                                            '<img src="d.png" role="presentation"><img src="IMG_1.jpg" alt="IMG_1.jpg">'})
    metric, issues = alt_text.analyze(ctx)
    row = metric["pages"][0]
    assert (row["images"], row["content"], row["decorative"], row["missing"]) == (5, 3, 2, 1)
    assert row["coverage"] == round(200 / 3, 1)
    assert {i.type for i in issues} == {"alt_missing", "alt_poor"}


def test_heading_structure_problems():
    ctx = ctx_for({
        "https://acme-shop.com/": "<h1>Main</h1><h2>A</h2><h3>B</h3>",              # clean
        "https://acme-shop.com/x": "<h2>No h1</h2><h4>skip</h4>",                  # missing H1 + skip
        "https://acme-shop.com/y": "<h1>One</h1><h1>Two</h1><h2></h2>",            # multiple + empty
    })
    metric, issues = headings.analyze(ctx)
    by_page = {}
    for i in issues:
        by_page.setdefault(i.page_url.rsplit("/", 1)[-1], set()).add(i.type)
    assert by_page == {"x": {"h1_missing", "heading_skip"}, "y": {"h1_multiple", "h1_empty"}}
    assert [r["points"] for r in metric["pages"]] == [100, 20, 60]
    assert headings.find_skips([1, 2, 4, 2, 3]) == ["H2 → H4"]
