"""All tunable settings in one place. Values come from environment variables (.env),
so the crawler limits and AI behaviour can change without touching code."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return default


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


USER_AGENT = "RankSightBot/1.0 (+SEO audit tool; respects robots.txt)"


@dataclass
class CrawlSettings:
    max_pages: int = field(default_factory=lambda: _int("MAX_PAGES", 30))
    max_depth: int = field(default_factory=lambda: _int("MAX_DEPTH", 3))
    concurrency: int = field(default_factory=lambda: _int("CONCURRENCY", 4))
    delay: float = field(default_factory=lambda: _float("CRAWL_DELAY", 0.4))
    timeout: float = field(default_factory=lambda: _float("REQUEST_TIMEOUT", 12))
    max_link_checks: int = field(default_factory=lambda: _int("MAX_LINK_CHECKS", 250))
    time_budget: float = field(default_factory=lambda: _float("CRAWL_TIME_BUDGET", 150))
    # Only tests turn this on, so they can crawl a mocked "localhost" site.
    allow_private_hosts: bool = False


# Hard upper limits a user cannot exceed from the UI (politeness + server safety).
MAX_PAGES_LIMIT = 100
MAX_DEPTH_LIMIT = 5


def force_ipv4() -> bool:
    return _bool("FORCE_IPV4")


def transport_kwargs() -> dict:
    """Binding to 0.0.0.0 forces IPv4 (some networks have broken IPv6 and connections hang)."""
    return {"local_address": "0.0.0.0"} if force_ipv4() else {}


def database_path() -> Path:
    p = Path(os.getenv("DATABASE_PATH", "data/ranksight.db"))
    return p if p.is_absolute() else ROOT / p


def pagespeed_enabled() -> bool:
    return _bool("ENABLE_PAGESPEED")
