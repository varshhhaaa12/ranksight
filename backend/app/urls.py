"""Small URL helpers shared by the crawler and analyzers."""
from urllib.parse import urldefrag, urljoin, urlsplit, urlunsplit

SKIP_EXTENSIONS = (
    ".pdf", ".zip", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".avif", ".ico", ".mp4",
    ".mp3", ".webm", ".css", ".js", ".json", ".xml", ".txt", ".md", ".rss", ".dmg", ".exe", ".woff", ".woff2",
)


def site_key(host: str) -> str:
    """www.example.com and example.com are treated as the same site."""
    host = (host or "").lower()
    return host[4:] if host.startswith("www.") else host


def normalise(url: str, base: str | None = None) -> str | None:
    """Absolute, fragment-free URL with a lowercase host. None for non-web links."""
    if not url:
        return None
    url = url.strip()
    if url.startswith(("mailto:", "tel:", "javascript:", "data:", "#")):
        return None
    if base:
        url = urljoin(base, url)
    url, _ = urldefrag(url)
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    host = parts.hostname.lower()
    if parts.port and parts.port not in (80, 443):
        host = f"{host}:{parts.port}"
    return urlunsplit((parts.scheme, host, parts.path or "/", parts.query, ""))


def is_internal(url: str, base_host: str) -> bool:
    return site_key(urlsplit(url).hostname or "") == site_key(base_host)


def looks_like_page(url: str) -> bool:
    return not urlsplit(url).path.lower().endswith(SKIP_EXTENSIONS)


def dedupe_key(url: str) -> str:
    """Key used to avoid crawling the same page twice: ignores scheme, www. and a trailing slash."""
    p = urlsplit(url)
    path = p.path.rstrip("/") or "/"
    return f"{site_key(p.hostname or '')}{path}?{p.query}" if p.query else f"{site_key(p.hostname or '')}{path}"


def short_path(url: str) -> str:
    p = urlsplit(url)
    return (p.path or "/") + (f"?{p.query}" if p.query else "")
