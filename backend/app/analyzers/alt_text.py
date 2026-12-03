"""Metric 4 - Image alt text coverage.

Decorative images (alt="", role="presentation", aria-hidden="true", 1x1 tracking pixels) are
correctly marked as decorative and are excluded. For the remaining "content" images:
coverage = images with non-empty alt text / content images.
"""
import re

from ..issues import make_issue
from ..urls import short_path
from .base import AuditContext, plural

GOOD, AVERAGE = 95, 80      # coverage %: good >= 95, average 80-95, poor < 80
FILENAME_RE = re.compile(r"\.(png|jpe?g|gif|svg|webp|avif)$|^(img|dsc|image|screenshot)[-_ ]?\d+", re.I)
GENERIC = {"image", "img", "photo", "picture", "graphic", "untitled", "placeholder", "alt", "icon", "banner"}


def is_poor_alt(alt: str) -> bool:
    return bool(FILENAME_RE.search(alt.strip())) or alt.strip().lower() in GENERIC


def band(cov: float) -> str:
    return "good" if cov >= GOOD else "average" if cov >= AVERAGE else "poor"


def analyze(ctx: AuditContext):
    rows, issues = [], []
    tot_content = tot_covered = tot_decor = tot_images = 0
    for p in ctx.pages:
        imgs = p.data.images
        content = [i for i in imgs if not i.decorative]
        missing = [i for i in content if i.alt is None]
        covered = [i for i in content if i.alt]
        poor = [i for i in covered if is_poor_alt(i.alt)]
        cov = 100 * len(covered) / len(content) if content else None
        tot_images += len(imgs)
        tot_content += len(content)
        tot_covered += len(covered)
        tot_decor += len(imgs) - len(content)
        rows.append({"url": p.final_url, "images": len(imgs), "content": len(content), "decorative": len(imgs) - len(content),
                     "with_alt": len(covered), "missing": len(missing), "poor": len(poor),
                     "coverage": None if cov is None else round(cov, 1)})
        if missing:
            listed = [{"src": i.src, "snippet": i.snippet} for i in missing[:8]]
            issues.append(make_issue(
                id=ctx.next_id("AT"), metric="alt_text", type="alt_missing", page_url=p.final_url,
                element="<img> without alt", snippet=missing[0].snippet,
                measured=plural(len(missing), "content image"), expected="Every content image has descriptive alt text",
                evidence=[{"label": "Content images on page", "value": str(len(content))},
                          {"label": "Missing alt attribute", "value": str(len(missing))},
                          {"label": "Page coverage", "value": f"{cov:.0f}%"},
                          *({"label": f"Image {n}", "value": i.src} for n, i in enumerate(missing[:4], 1))],
                extra={"missing_count": len(missing), "content_count": len(content), "page_coverage": round(cov, 1),
                       "images": listed, "path": short_path(p.final_url),
                       "page_title": p.data.title, "h1": next((h.text for h in p.data.headings if h.level == 1), None)}))
        if poor:
            issues.append(make_issue(
                id=ctx.next_id("AT"), metric="alt_text", type="alt_poor", page_url=p.final_url,
                element="<img alt=…>", snippet=poor[0].snippet, measured=plural(len(poor), "image"),
                expected="Alt text that describes the image's content or purpose", affects_score=False,
                evidence=[*({"label": "Alt text", "value": f'"{i.alt}" → {i.src}'} for i in poor[:5])],
                extra={"images": [{"src": i.src, "alt": i.alt, "snippet": i.snippet} for i in poor[:8]],
                       "page_title": p.data.title, "path": short_path(p.final_url)}))
    coverage = 100 * tot_covered / tot_content if tot_content else None
    missing_total = sum(r["missing"] for r in rows)
    metric = {
        "key": "alt_text",
        "passed": (coverage is None and bool(rows)) or (coverage is not None and coverage >= GOOD),
        "headline": (f"{coverage:.1f}% of content images have alt text ({band(coverage)})" if coverage is not None
                     else "No content images found on the crawled pages" if rows else "No pages could be analysed"),
        "values": [
            {"label": "Images found", "value": tot_images},
            {"label": "Content images", "value": tot_content},
            {"label": "Decorative (excluded)", "value": tot_decor},
            {"label": "With alt text", "value": tot_covered},
            {"label": "Missing alt", "value": missing_total},
            {"label": "Coverage", "value": f"{coverage:.1f}%" if coverage is not None else "n/a"},
        ],
        "thresholds": [f"Good: ≥ {GOOD}% coverage", f"Average: {AVERAGE}–{GOOD}%", f"Poor: below {AVERAGE}%",
                       "Pass rule: site-wide coverage ≥ 95%",
                       "alt=\"\" / role=presentation / aria-hidden images are treated as intentionally decorative"],
        "method": "Score = content images with alt text ÷ all content images × 100 (counted per page, as each page is a separate document). "
                  "File-name-like alt text is flagged as a low-priority quality issue but still counts as covered.",
        "why": "Alt text lets visually impaired visitors understand your images and helps your visuals appear in image search. "
               "It is both an accessibility requirement and an SEO signal.",
        "limitations": "Whether an image is truly decorative is a human judgement; we rely on how the page marks it up. "
                       "Images injected by JavaScript or set as CSS backgrounds are not seen.",
        "pages": rows,
        "facts": {"content": tot_content, "covered": tot_covered, "has_pages": bool(rows)},
    }
    return metric, issues


def score(facts: dict, issues: list[dict], resolved: list[dict] = ()) -> float | None:
    if not facts["has_pages"]:
        return None
    if not facts["content"]:
        return 100.0       # measured: there are simply no content images to describe
    fixed = sum(i["extra"].get("missing_count", 0) for i in resolved if i["type"] == "alt_missing")
    return min(100.0, 100 * (facts["covered"] + fixed) / facts["content"])
