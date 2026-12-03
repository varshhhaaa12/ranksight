"""Breadth-first crawler for one website + internal link verification.

How it works:
1. Read robots.txt and obey it for our user agent (and its Crawl-delay, capped at 3s).
2. Start from the home page; fetch pages level by level (depth 0, 1, 2 ...), a few at a time.
3. For every HTML page: time the response (TTFB + total), parse it, queue new internal links.
4. Afterwards, check internal links we did NOT crawl (HEAD, falling back to GET) so the broken
   link report covers every internal link we found, not just the pages we visited.

Politeness/safety: limited concurrency, a pause between batches, request timeouts,
a page limit, a depth limit, an overall time budget, and the SSRF HostGuard before every request.
"""
import asyncio
import time
from dataclasses import dataclass, field
from typing import Callable
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx

from .config import USER_AGENT, CrawlSettings, transport_kwargs
from .extractor import PageData, parse_page
from .url_validator import HostGuard, UnsafeURL
from .urls import dedupe_key, is_internal, looks_like_page, normalise

TEMPORARY_STATUSES = {429, 502, 503, 504}   # may be rate limiting / blips: retried before judging
MAX_HTML_BYTES = 3_000_000


class SiteUnreachable(Exception):
    pass


@dataclass
class FetchedPage:
    url: str
    final_url: str
    depth: int
    status: int | None
    redirected: bool = False
    redirect_chain: list[str] = field(default_factory=list)
    content_type: str = ""
    ttfb_ms: float | None = None
    total_ms: float | None = None
    size_bytes: int = 0
    data: PageData | None = None
    error: str | None = None          # crawl failure (timeout, DNS, blocked...) - not an SEO issue
    found_on: str | None = None

    @property
    def ok_html(self) -> bool:
        return self.data is not None


@dataclass
class LinkCheck:
    url: str
    status: int | None
    category: str                     # ok | redirect | broken | unverified
    final_url: str = ""
    note: str = ""
    attempts: int = 1


@dataclass
class CrawlResult:
    start_url: str
    host: str
    pages: list[FetchedPage] = field(default_factory=list)
    link_sources: dict[str, list[dict]] = field(default_factory=dict)   # link -> [{page, text, snippet}]
    link_checks: dict[str, LinkCheck] = field(default_factory=dict)
    robots_found: bool = False
    robots_blocked: list[str] = field(default_factory=list)
    crawl_delay: float = 0.0
    discovered: int = 0
    limit_reached: bool = False
    links_not_checked: int = 0
    elapsed_s: float = 0.0

    def html_pages(self) -> list[FetchedPage]:
        return [p for p in self.pages if p.ok_html]

    def failed_pages(self) -> list[FetchedPage]:
        return [p for p in self.pages if p.error or (p.status and p.status >= 400)]


Emit = Callable[[str, dict], None]


def _noop(_kind: str, _payload: dict) -> None:
    pass


class Crawler:
    def __init__(self, settings: CrawlSettings, emit: Emit = _noop, transport: httpx.AsyncBaseTransport | None = None):
        self.s = settings
        self.emit = emit
        self.guard = HostGuard(allow_private=settings.allow_private_hosts)
        self._transport = transport

    def _client(self) -> httpx.AsyncClient:
        async def guard_hook(request: httpx.Request):
            await self.guard.check(request.url.host)

        return httpx.AsyncClient(
            transport=self._transport or httpx.AsyncHTTPTransport(retries=0, **transport_kwargs()),
            headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5"},
            timeout=httpx.Timeout(self.s.timeout, connect=min(8.0, self.s.timeout)),
            follow_redirects=True, max_redirects=6, event_hooks={"request": [guard_hook]},
        )

    # ---------- robots.txt ----------
    async def _load_robots(self, client: httpx.AsyncClient, result: CrawlResult) -> RobotFileParser:
        rp = RobotFileParser()
        parts = urlsplit(result.start_url)
        robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
        try:
            resp = await client.get(robots_url)
            if resp.status_code == 200 and "html" not in resp.headers.get("content-type", ""):
                rp.parse(resp.text.splitlines())
                result.robots_found = True
                delay = rp.crawl_delay(USER_AGENT) or rp.crawl_delay("*")
                result.crawl_delay = min(float(delay), 3.0) if delay else 0.0
            else:
                rp.parse([])       # no robots.txt = everything allowed
        except (httpx.HTTPError, UnsafeURL):
            rp.parse([])
        self.emit("robots", {"found": result.robots_found, "crawl_delay": result.crawl_delay, "url": robots_url})
        return rp

    # ---------- page fetch ----------
    async def _fetch(self, client: httpx.AsyncClient, url: str, depth: int, found_on: str | None) -> FetchedPage:
        page = FetchedPage(url=url, final_url=url, depth=depth, status=None, found_on=found_on)
        for attempt in (1, 2):
            started = time.perf_counter()
            try:
                async with client.stream("GET", url) as resp:
                    page.ttfb_ms = round((time.perf_counter() - started) * 1000, 1)
                    page.status = resp.status_code
                    page.final_url = str(resp.url)
                    page.redirect_chain = [str(r.url) for r in resp.history]
                    page.redirected = bool(resp.history)
                    page.content_type = resp.headers.get("content-type", "")
                    body = b""
                    if "html" in page.content_type and resp.status_code < 400:
                        async for chunk in resp.aiter_bytes():
                            body += chunk
                            if len(body) > MAX_HTML_BYTES:
                                break
                    page.total_ms = round((time.perf_counter() - started) * 1000, 1)
                    page.size_bytes = len(body)
                    page.error = None
                    if body:
                        html = body.decode(resp.encoding or "utf-8", errors="replace")
                        page.data = parse_page(html, page.final_url)
                if page.status in TEMPORARY_STATUSES and attempt == 1:
                    await asyncio.sleep(1.5)
                    continue
                return page
            except UnsafeURL as exc:
                page.error = f"Blocked for safety: {exc}"
                return page
            except httpx.TimeoutException:
                page.error = f"Timed out after {self.s.timeout:.0f}s"
            except httpx.TooManyRedirects:
                page.error = "Too many redirects (possible redirect loop)"
                return page
            except httpx.HTTPError as exc:
                page.error = f"Connection failed ({type(exc).__name__})"
            if attempt == 1:
                await asyncio.sleep(1.0)
        return page

    # ---------- main crawl ----------
    async def crawl(self, start_url: str) -> CrawlResult:
        started = time.monotonic()
        host = urlsplit(start_url).hostname or ""
        result = CrawlResult(start_url=start_url, host=host)
        async with self._client() as client:
            robots = await self._load_robots(client, result)
            delay = max(self.s.delay, result.crawl_delay)

            home = await self._fetch(client, start_url, 0, None)
            if home.error or home.status is None:
                raise SiteUnreachable(home.error or "No response from the website.")
            if home.status >= 400:
                raise SiteUnreachable(f"The home page returned HTTP {home.status}.")
            # Follow a home-page redirect to another host (e.g. notion.so -> notion.com)
            final_host = urlsplit(home.final_url).hostname or host
            if not is_internal(home.final_url, host):
                result.host = host = final_host
            result.start_url = home.final_url

            seen: set[str] = {dedupe_key(start_url), dedupe_key(home.final_url)}
            queue: list[tuple[str, int, str | None]] = []

            analysed: set[str] = set()

            def accept(page: FetchedPage):
                # Two URLs can lead to the same page (e.g. /moved redirects to /about, fetched in the same batch).
                # Analyse each final page only once; the redirect itself is still checked as a link.
                fkey = dedupe_key(page.final_url)
                if page.ok_html and fkey in analysed:
                    return
                if page.ok_html:
                    analysed.add(fkey)
                result.pages.append(page)
                self.emit("page", {
                    "url": page.final_url, "depth": page.depth, "status": page.status, "ms": page.total_ms,
                    "ttfb": page.ttfb_ms, "error": page.error, "html": page.ok_html,
                })
                if not page.ok_html:
                    return
                if page.final_url != page.url:
                    seen.add(dedupe_key(page.final_url))
                for link in page.data.links:
                    if not is_internal(link.url, host) or "/cdn-cgi/" in link.url:
                        continue     # external, or Cloudflare infrastructure (e.g. email obfuscation) - not a page
                    result.link_sources.setdefault(link.url, []).append(
                        {"page": page.final_url, "text": link.text, "snippet": link.snippet})
                    key = dedupe_key(link.url)
                    if key in seen or not looks_like_page(link.url):
                        continue
                    seen.add(key)
                    result.discovered += 1
                    if not robots.can_fetch(USER_AGENT, link.url):
                        result.robots_blocked.append(link.url)
                        continue
                    if page.depth + 1 <= self.s.max_depth:
                        queue.append((link.url, page.depth + 1, page.final_url))
                self.emit("progress", self._progress(result, len(queue)))

            result.discovered += 1   # the home page
            accept(home)

            while queue and len(result.pages) < self.s.max_pages:
                if time.monotonic() - started > self.s.time_budget:
                    self.emit("log", {"level": "warn", "msg": "Time budget reached; stopping the crawl with partial coverage."})
                    result.limit_reached = True
                    break
                room = self.s.max_pages - len(result.pages)
                batch, queue = queue[: min(self.s.concurrency, room)], queue[min(self.s.concurrency, room):]
                pages = await asyncio.gather(*(self._fetch(client, u, d, f) for u, d, f in batch))
                for p in pages:
                    accept(p)
                await asyncio.sleep(delay)
            if queue:
                result.limit_reached = True
            result.elapsed_s = round(time.monotonic() - started, 1)
        return result

    def _progress(self, result: CrawlResult, queued: int) -> dict:
        return {"discovered": result.discovered, "crawled": len(result.pages),
                "html": len(result.html_pages()), "failed": len(result.failed_pages()), "queued": queued}

    # ---------- link verification ----------
    async def verify_links(self, result: CrawlResult) -> None:
        """Every internal link gets a verdict: ok / redirect / broken / unverified."""
        fetched = {}
        for p in result.pages:
            fetched[p.url] = p
            fetched.setdefault(p.final_url, p)
        to_check = []
        for link in result.link_sources:
            page = fetched.get(link)
            if page is not None:
                result.link_checks[link] = self._verdict_from_page(link, page)
            else:
                to_check.append(link)
        if len(to_check) > self.s.max_link_checks:
            result.links_not_checked = len(to_check) - self.s.max_link_checks
            to_check = to_check[: self.s.max_link_checks]
        self.emit("links_start", {"total": len(result.link_sources), "to_request": len(to_check)})
        done = 0
        async with self._client() as client:
            for i in range(0, len(to_check), self.s.concurrency * 2):
                batch = to_check[i: i + self.s.concurrency * 2]
                checks = await asyncio.gather(*(self._check(client, u) for u in batch))
                for c in checks:
                    result.link_checks[c.url] = c
                done += len(batch)
                self.emit("links_progress", {"checked": done, "total": len(to_check),
                                             "broken": sum(1 for c in result.link_checks.values() if c.category == "broken")})
                await asyncio.sleep(self.s.delay / 2)

    @staticmethod
    def _verdict_from_page(link: str, page: FetchedPage) -> LinkCheck:
        if page.status is None:
            return LinkCheck(link, None, "unverified", page.final_url, page.error or "no response", attempts=2)
        cat = "broken" if page.status >= 400 and page.status not in TEMPORARY_STATUSES else (
            "unverified" if page.status in TEMPORARY_STATUSES else ("redirect" if page.redirected else "ok"))
        return LinkCheck(link, page.status, cat, page.final_url,
                         "Checked twice; still failing" if cat == "unverified" else "", attempts=2 if cat == "unverified" else 1)

    async def _check(self, client: httpx.AsyncClient, url: str) -> LinkCheck:
        last = LinkCheck(url, None, "unverified", url, "")
        for attempt in (1, 2):
            try:
                resp = await client.head(url)
                if resp.status_code >= 400:
                    resp = await client.get(url)     # some servers mishandle HEAD: confirm every error with GET
                status = resp.status_code
                final = str(resp.url)
                if status in TEMPORARY_STATUSES:
                    last = LinkCheck(url, status, "unverified", final, f"HTTP {status} is often temporary (rate limit / overload)", attempt)
                elif status >= 400:
                    return LinkCheck(url, status, "broken", final, "", attempt)
                else:
                    return LinkCheck(url, status, "redirect" if resp.history else "ok", final, "", attempt)
            except UnsafeURL as exc:
                return LinkCheck(url, None, "unverified", url, f"Not requested: {exc}", attempt)
            except httpx.TimeoutException:
                last = LinkCheck(url, None, "unverified", url, "Timed out", attempt)
            except httpx.HTTPError as exc:
                last = LinkCheck(url, None, "unverified", url, f"Network error ({type(exc).__name__})", attempt)
            if attempt == 1:
                await asyncio.sleep(1.0)
        return last
