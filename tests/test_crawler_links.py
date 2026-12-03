import asyncio

import pytest

from backend.app.crawler import Crawler, SiteUnreachable
from tests.fakesite import page, transport


def crawl(settings, site=None):
    async def go():
        c = Crawler(settings, transport=transport(site) if site else transport())
        r = await c.crawl("https://acme-shop.com/")
        await c.verify_links(r)
        return r
    return asyncio.run(go())


def test_broken_redirect_and_unverified_links(settings):
    r = crawl(settings)
    cat = {u.replace("https://acme-shop.com", ""): c.category for u, c in r.link_checks.items()}
    assert cat["/old-page"] == "broken" and r.link_checks["https://acme-shop.com/old-page"].status == 404
    assert cat["/moved"] == "redirect"          # a redirect is NOT a broken link
    assert cat["/flaky"] == "unverified"        # 503 twice = unverified, not broken
    assert not any("external.com" in u for u in r.link_checks)   # external domains are not internal links
    assert r.link_sources["https://acme-shop.com/old-page"][0]["page"] == "https://acme-shop.com/"


def test_no_duplicate_pages(settings):
    r = crawl(settings)
    urls = [p.final_url for p in r.html_pages()]
    assert len(urls) == len(set(urls)) == 3       # /, /pricing, /about (the /moved redirect lands on /about)


def test_unreachable_home_page_is_a_crawl_failure(settings):
    with pytest.raises(SiteUnreachable):
        crawl(settings, {"/": (500, "down")})


def test_empty_website_still_audits(settings):
    r = crawl(settings, {"/": (200, page("Just a single landing page here", None, "<p>hi</p>"))})
    assert len(r.html_pages()) == 1 and r.link_checks == {}
