"""SQLite storage for audit history (one row per audit, the full report stored as JSON)."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .config import database_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS audits (
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL,
    domain TEXT NOT NULL,
    site_name TEXT,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL,
    score REAL,
    issues INTEGER,
    pages INTEGER,
    report TEXT
);
CREATE INDEX IF NOT EXISTS idx_audits_domain ON audits(domain, created_at);
"""


@contextmanager
def connect(path: Path | None = None):
    path = path or database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


def save(report: dict) -> None:
    with connect() as c:
        c.execute("INSERT OR REPLACE INTO audits VALUES (?,?,?,?,?,?,?,?,?,?)", (
            report["id"], report["site"]["url"], report["site"]["domain"], report["site"]["name"],
            report["started_at"], report.get("status", "completed"), report["score"]["overall"],
            len(report["issues"]), report["crawl"]["analysed"], json.dumps(report)))


def save_failed(audit_id: str, url: str, domain: str, name: str, created: str, error: dict) -> None:
    with connect() as c:
        c.execute("INSERT OR REPLACE INTO audits VALUES (?,?,?,?,?,?,?,?,?,?)",
                  (audit_id, url, domain, name, created, "failed", None, None, None, json.dumps({"error": error})))


def load(audit_id: str) -> dict | None:
    with connect() as c:
        row = c.execute("SELECT report, status FROM audits WHERE id=?", (audit_id,)).fetchone()
    if not row or row["status"] != "completed":
        return None
    return json.loads(row["report"])


def history(limit: int = 50) -> list[dict]:
    with connect() as c:
        rows = c.execute("SELECT id,url,domain,site_name,created_at,status,score,issues,pages FROM audits "
                         "ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]
