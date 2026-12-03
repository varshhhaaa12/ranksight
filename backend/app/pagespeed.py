"""Optional: Google PageSpeed Insights for the home page (real Lighthouse lab data + field data
when Google has it). Shown next to Metric 3, never mixed into our score."""
import os

import httpx

from .config import transport_kwargs

API = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"


async def run(url: str) -> dict:
    params = {"url": url, "strategy": "mobile", "category": "performance"}
    if os.getenv("PAGESPEED_API_KEY"):
        params["key"] = os.getenv("PAGESPEED_API_KEY")
    async with httpx.AsyncClient(transport=httpx.AsyncHTTPTransport(**transport_kwargs()), timeout=70) as c:
        r = await c.get(API, params=params)
        r.raise_for_status()
        data = r.json()
    lh = data.get("lighthouseResult", {})
    audits = lh.get("audits", {})
    pick = lambda k: (audits.get(k) or {}).get("displayValue")
    field = (data.get("loadingExperience") or {}).get("metrics") or {}
    fv = lambda k: (field.get(k) or {}).get("percentile")
    return {
        "url": url, "strategy": "mobile",
        "performance_score": round((lh.get("categories", {}).get("performance", {}).get("score") or 0) * 100),
        "lab": {"LCP": pick("largest-contentful-paint"), "CLS": pick("cumulative-layout-shift"),
                "TBT": pick("total-blocking-time"), "FCP": pick("first-contentful-paint"), "Speed Index": pick("speed-index")},
        "field": {"LCP (p75, ms)": fv("LARGEST_CONTENTFUL_PAINT_MS"), "INP (p75, ms)": fv("INTERACTION_TO_NEXT_PAINT"),
                  "CLS (p75 ×100)": fv("CUMULATIVE_LAYOUT_SHIFT_SCORE")} if field else None,
    }
