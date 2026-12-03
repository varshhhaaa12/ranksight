"""Step 1 of the pipeline: is this URL safe and sensible to crawl?

Why it matters: the server fetches whatever URL a user types. Without checks, someone could
make our server request internal addresses (http://localhost:8000/admin, cloud metadata at
169.254.169.254, a home router at 192.168.1.1). This is called SSRF. We block it by resolving the
host name and refusing any private, loopback, link-local or reserved IP address.
"""
import asyncio
import ipaddress
import re
import socket
from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit


class InvalidURL(ValueError):
    """The text is not a usable website URL (bad format, wrong scheme...)."""


class UnsafeURL(ValueError):
    """The URL points somewhere we refuse to crawl (private network, localhost...)."""


HOST_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$", re.I)
BLOCKED_HOSTNAMES = {"localhost", "localhost.localdomain", "metadata.google.internal"}


@dataclass
class ValidatedURL:
    url: str          # normalised start URL, e.g. https://www.notion.com/
    host: str         # www.notion.com
    domain: str       # notion.com  (www. removed, used as the "site")
    site_name: str    # Notion


def normalise_input(raw: str | None) -> str:
    if raw is None or not str(raw).strip():
        raise InvalidURL("Please enter a website URL, for example https://www.notion.com")
    text = str(raw).strip()
    if any(c.isspace() for c in text):
        raise InvalidURL("A URL cannot contain spaces.")
    if "://" not in text:
        text = "https://" + text          # people often type "notion.com"
    return text


def validate_format(raw: str | None) -> ValidatedURL:
    """Checks the URL's shape only (no network). Raises InvalidURL / UnsafeURL."""
    text = normalise_input(raw)
    parts = urlsplit(text)
    if parts.scheme.lower() not in ("http", "https"):
        raise InvalidURL(f"Only http and https websites can be audited (got '{parts.scheme}').")
    if parts.username or parts.password:
        raise UnsafeURL("URLs containing a username or password are not allowed.")
    host = (parts.hostname or "").lower().rstrip(".")
    if not host:
        raise InvalidURL("The URL has no website address after https://")
    if parts.port not in (None, 80, 443):
        raise UnsafeURL("Only standard web ports (80 and 443) are allowed.")
    if host in BLOCKED_HOSTNAMES or host.endswith(".local") or host.endswith(".internal"):
        raise UnsafeURL("Local and internal addresses cannot be audited.")
    try:
        ipaddress.ip_address(host.strip("[]"))
        is_ip = True
    except ValueError:
        is_ip = False
    if is_ip:
        raise UnsafeURL("Please use the website's domain name, not a raw IP address.")
    if not HOST_RE.match(host):
        raise InvalidURL(f"'{host}' does not look like a valid domain name.")
    path = parts.path or "/"
    url = urlunsplit((parts.scheme.lower(), host, path, parts.query, ""))
    domain = host[4:] if host.startswith("www.") else host
    name = domain.split(".")[0].replace("-", " ").title()
    return ValidatedURL(url=url, host=host, domain=domain, site_name=name)


def is_public_ip(ip: str) -> bool:
    addr = ipaddress.ip_address(ip)
    return addr.is_global and not addr.is_multicast


async def resolve_public(host: str) -> list[str]:
    """Resolve DNS and make sure every address is public. Raises UnsafeURL / InvalidURL."""
    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise InvalidURL(f"The domain '{host}' could not be found (DNS lookup failed).")
    ips = sorted({info[4][0] for info in infos})
    private = [ip for ip in ips if not is_public_ip(ip)]
    if private:
        raise UnsafeURL(f"'{host}' resolves to a private or reserved address ({private[0]}); refusing to crawl it.")
    return ips


class HostGuard:
    """Checked before EVERY request, including redirects, so a public site cannot
    redirect our crawler into a private network. Results are cached per host."""

    def __init__(self, allow_private: bool = False):
        self.allow_private = allow_private
        self._cache: dict[str, str | None] = {}   # host -> error message or None

    async def check(self, host: str) -> None:
        if self.allow_private:
            return
        host = host.lower()
        if host not in self._cache:
            try:
                validate_format(f"https://{host}/")
                await resolve_public(host)
                self._cache[host] = None
            except ValueError as exc:
                self._cache[host] = str(exc)
        if self._cache[host]:
            raise UnsafeURL(self._cache[host])
