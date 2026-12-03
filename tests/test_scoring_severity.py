from backend.app import scoring, severity
from backend.app.issues import make_issue


def metrics(tm_pages=4, links=10, points=(100, 100), content=10, covered=10, h_pages=4):
    return {"title_meta": {"facts": {"pages": tm_pages}}, "broken_links": {"facts": {"checked": links}},
            "performance": {"facts": {"points": list(points)}},
            "alt_text": {"facts": {"content": content, "covered": covered, "has_pages": True}},
            "headings": {"facts": {"pages": h_pages}}}


def issue(id, metric, type, page="https://a.com/x", **extra):
    i = make_issue(id=id, metric=metric, type=type, page_url=page, element="", snippet="", measured="m",
                   expected="e", evidence=[], extra=extra)
    return i


def test_perfect_site_scores_100_and_weights_favour_important_metrics():
    r = scoring.compute(metrics(), [])
    assert r["overall"] == 100 and sum(scoring.WEIGHTS.values()) == 100
    w = {k: m["weight"] for k, m in r["metrics"].items()}
    assert w["title_meta"] == w["broken_links"] == 25            # the two RSG-mandatory metrics count most
    assert w["title_meta"] > w["performance"] > w["alt_text"]


def test_broken_link_costs_more_than_missing_alt_text():
    """Same 50-point drop inside a metric must cost more overall on a heavier metric."""
    links = scoring.compute(metrics(), [issue(f"BL-{n}", "broken_links", "broken_link").to_dict() for n in range(5)])
    alt = scoring.compute(metrics(covered=5), [])
    assert links["metrics"]["broken_links"]["score"] == alt["metrics"]["alt_text"]["score"] == 50
    assert links["overall"] == 87.5 and alt["overall"] == 92.5


def test_score_calculation_and_projection_use_same_engine():
    issues = [issue("TM-1", "title_meta", "title_short").to_dict(),
              issue("BL-1", "broken_links", "broken_link").to_dict(),
              issue("AT-1", "alt_text", "alt_missing", missing_count=5).to_dict()]
    m = metrics(covered=5)
    r = scoring.compute(m, issues)
    # title/meta: 1 of 8 checks fails -> 87.5 ; links: 100-10 = 90 ; alt: 5/10 = 50
    assert r["metrics"]["title_meta"]["score"] == 87.5
    assert r["metrics"]["broken_links"]["score"] == 90
    assert r["metrics"]["alt_text"]["score"] == 50
    assert r["overall"] == round(87.5 * .25 + 90 * .25 + 100 * .20 + 100 * .15 + 50 * .15, 1)
    p = scoring.project(m, issues, {"BL-1", "AT-1"})
    assert p["projected"]["metrics"]["broken_links"]["score"] == 100
    assert p["projected"]["metrics"]["alt_text"]["score"] == 100
    assert p["improvement"] == round(p["projected"]["overall"] - r["overall"], 1)


def test_unavailable_metric_is_not_rewarded():
    r = scoring.compute(metrics(links=0, points=()), [])
    assert r["metrics"]["broken_links"]["score"] is None and r["metrics"]["performance"]["contribution"] == 0
    assert r["overall"] == 55 and r["complete"] is False      # 100 - 25 (links) - 20 (performance)


def test_performance_issues_are_not_simulated():
    i = issue("PF-1", "performance", "slow_ttfb")
    i.projectable = False
    p = scoring.project(metrics(points=(50,)), [i.to_dict()], {"PF-1"})
    assert p["ignored_ids"] == ["PF-1"] and p["improvement"] == 0


def test_severity_rules_key_page_and_caps():
    home = issue("TM-1", "title_meta", "title_missing", page="https://a.com/")
    blog = issue("TM-2", "title_meta", "title_missing", page="https://a.com/blog/post")
    skip = issue("HS-1", "headings", "heading_skip", page="https://a.com/")
    poor = issue("AT-1", "alt_text", "alt_poor", page="https://a.com/")
    poor.affects_score = False
    severity.classify([home, blog, skip, poor], {"https://a.com/": "home page"}, total_pages=10)
    assert home.severity == "critical" and "key page" in home.severity_reason
    assert blog.severity == "high"
    assert skip.severity == "low"              # skips are never escalated on key pages
    assert poor.severity == "low"
