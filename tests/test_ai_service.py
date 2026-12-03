import asyncio
import json

from backend.app import ai_service
from backend.app.ai_service import AIError
from tests.conftest import fake_llm_ok


def issues():
    from backend.app.issues import make_issue
    t = make_issue(id="TM-001", metric="title_meta", type="title_short", page_url="https://a.com/pricing", element="<title>",
                   snippet="", measured="7 characters", expected="30–60", evidence=[], extra={"current_title": "Pricing"})
    b = make_issue(id="BL-001", metric="broken_links", type="broken_link", page_url="https://a.com/", element="<a>",
                   snippet="", measured="404", expected="200", evidence=[],
                   extra={"broken_url": "https://a.com/prcing", "candidates": ["https://a.com/pricing"]})
    out = [t.to_dict(), b.to_dict()]
    for i in out:
        i["severity"], i["score_gain"] = "high", 1.0
    return out


def run(llm):
    items = issues()
    summary = asyncio.run(ai_service.recommend(items, "a.com", llm=llm, limit=10))
    return items, summary


def test_llm_failure_falls_back_to_rules():
    async def broken(prompt, model):
        raise AIError("HTTP 503 from gemini")
    items, summary = run(broken)
    assert summary["ai_written"] == 0
    assert all(i["recommendation"]["source"] == "rules" and i["recommendation"]["steps"] for i in items)


def test_invalid_json_falls_back():
    async def garbage(prompt, model):
        return "Sure! Here are some tips: ..."
    items, _ = run(garbage)
    assert {i["recommendation"]["source"] for i in items} == {"rules"}


def test_valid_reply_is_used_and_checked():
    items, summary = run(fake_llm_ok)
    t = next(i for i in items if i["id"] == "TM-001")["recommendation"]
    assert t["source"] == "ai" and t["proposed"]["kind"] == "title"
    assert t["check"]["passed"] is True and "characters" in t["check"]["detail"]


def test_invented_url_is_discarded():
    async def inventive(prompt, model):
        return json.dumps({"recommendations": [{"issue_id": "BL-001", "solution": "Point it elsewhere", "steps": ["x"],
                                                "proposed": {"kind": "link", "value": "https://a.com/made-up"}}]})
    items, _ = run(inventive)
    rec = next(i for i in items if i["id"] == "BL-001")["recommendation"]
    assert rec["proposed"] is None and rec["check"]["passed"] is False


def test_too_long_ai_title_is_flagged_not_hidden():
    async def long_title(prompt, model):
        return json.dumps({"recommendations": [{"issue_id": "TM-001", "solution": "Longer title", "steps": ["x"],
                                                "proposed": {"kind": "title", "value": "X" * 80}}]})
    items, _ = run(long_title)
    rec = items[0]["recommendation"]
    assert rec["check"]["passed"] is False and "80 characters" in rec["check"]["detail"]
