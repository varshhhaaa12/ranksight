"""Turns raw HTML into the facts the five analyzers need.

BeautifulSoup with the built-in "html.parser" is forgiving: malformed HTML (unclosed tags,
bad nesting) still parses, so one messy page never crashes the audit.
"""
import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup, Tag

from .urls import normalise

WS = re.compile(r"\s+")
SNIPPET_MAX = 220


def clean(text: str | None) -> str:
    return WS.sub(" ", text or "").strip()


def snippet(tag: Tag) -> str:
    """Opening tag only, e.g. <img src="/hero.png" class="x">, trimmed for display as evidence."""
    html = str(tag)
    end = html.find(">")
    opening = html[: end + 1] if end != -1 else html
    return opening if len(opening) <= SNIPPET_MAX else opening[: SNIPPET_MAX - 1] + "…>"


@dataclass
class Heading:
    level: int
    text: str
    snippet: str


@dataclass
class Image:
    src: str
    alt: str | None          # None = attribute missing; "" = intentionally empty
    decorative: bool          # alt="" / role=presentation / aria-hidden / tracking pixel
    snippet: str


@dataclass
class Link:
    url: str
    text: str
    snippet: str


@dataclass
class PageData:
    title: str | None = None
    title_count: int = 0
    title_snippet: str = ""
    meta_description: str | None = None
    meta_count: int = 0
    meta_snippet: str = ""
    lang: str = ""
    headings: list[Heading] = field(default_factory=list)
    images: list[Image] = field(default_factory=list)
    links: list[Link] = field(default_factory=list)
    word_count: int = 0
    noindex: bool = False


def _is_decorative(img: Tag) -> bool:
    if img.get("alt") is not None and clean(img.get("alt")) == "":
        return True
    if (img.get("role") or "").lower() in ("presentation", "none"):
        return True
    if (img.get("aria-hidden") or "").lower() == "true":
        return True
    # 1x1 tracking pixels are not content
    w, h = str(img.get("width", "")), str(img.get("height", ""))
    return w in ("0", "1") and h in ("0", "1")


def parse_page(html: str, page_url: str) -> PageData:
    soup = BeautifulSoup(html, "html.parser")
    data = PageData()

    titles = [t for t in soup.find_all("title") if not t.find_parent("svg")]
    data.title_count = len(titles)
    if titles:
        data.title = clean(titles[0].get_text())
        data.title_snippet = f"<title>{data.title}</title>"

    metas = [m for m in soup.find_all("meta") if (m.get("name") or "").lower() == "description"]
    data.meta_count = len(metas)
    if metas:
        data.meta_description = clean(metas[0].get("content"))
        data.meta_snippet = snippet(metas[0])

    robots = [m for m in soup.find_all("meta") if (m.get("name") or "").lower() == "robots"]
    data.noindex = any("noindex" in (m.get("content") or "").lower() for m in robots)
    html_tag = soup.find("html")
    data.lang = (html_tag.get("lang") or "") if isinstance(html_tag, Tag) else ""

    for h in soup.find_all(re.compile(r"^h[1-6]$")):
        data.headings.append(Heading(level=int(h.name[1]), text=clean(h.get_text(" "))[:160], snippet=snippet(h)))

    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src") or ""
        if not src and img.get("srcset"):
            src = img.get("srcset").split(",")[0].split()[0]
        alt = img.get("alt")
        data.images.append(Image(
            src=normalise(src, page_url) or src[:200], alt=None if alt is None else clean(alt),
            decorative=_is_decorative(img), snippet=snippet(img)))

    seen = set()
    for a in soup.find_all("a", href=True):
        url = normalise(a["href"], page_url)
        if not url or url in seen:
            continue
        seen.add(url)
        data.links.append(Link(url=url, text=clean(a.get_text(" "))[:80], snippet=snippet(a)))

    body = soup.find("body")
    if isinstance(body, Tag):
        for t in body(["script", "style", "noscript"]):
            t.decompose()
        data.word_count = len(body.get_text(" ").split())
    return data
