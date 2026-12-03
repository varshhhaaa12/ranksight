import json

import pytest

from backend.app import main
from backend.app.config import CrawlSettings
from tests.fakesite import transport


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("ENABLE_PAGESPEED", "false")
    yield


@pytest.fixture
def settings():
    s = CrawlSettings()
    s.allow_private_hosts, s.delay, s.timeout, s.max_pages, s.max_depth = True, 0, 5, 20, 3
    return s


async def fake_llm_ok(prompt: str, model: str) -> str:
    """Returns a valid recommendation for every issue id in the prompt."""
    import re
    ids = re.findall(r'"id": "([A-Z]{2}-\d{3})"', prompt)
    recs = []
    for i in ids:
        r = {"issue_id": i, "solution": "Do the fix.", "why": "Because.", "steps": ["a", "b"],
             "benefit_seo": "may help", "benefit_ux": "clearer", "assumptions": "none", "proposed": None}
        if i.startswith("TM"):
            r["proposed"] = {"kind": "title", "value": "Acme Pricing – Plans for Handmade Ceramics"}
        recs.append(r)
    return json.dumps({"recommendations": recs})


@pytest.fixture
def api_mode():
    """Point the FastAPI app at the fake site and the fake LLM."""
    main.TEST_SETTINGS.update(allow_private=True, transport=transport(), llm=fake_llm_ok, delay=0, timeout=5)
    yield
    main.TEST_SETTINGS.clear()
