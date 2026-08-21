"""Bucket assignment. Five buckets here; runner.py adds the sixth (ERROR)."""

from .extract import is_boilerplate_only, types_of

BUCKETS = ("JSONLD", "ARTICLE", "LIST", "OG_ONLY", "NOTHING", "BLOCKED", "ERROR")

# Below this, a response is a block page or an empty JS shell rather than
# a document. Crude on purpose -- see PROGRESS.md for where it misfires.
MIN_REAL_PAGE = 5000


def classify(
    page: str,
    jsonld: list,
    og: dict,
    article: dict | None = None,
    listing: dict | None = None,
) -> str:
    """Exactly one bucket, checked in this order.

    The order is the extraction cascade from PLAN.md §3: stop at the first
    layer that succeeds. L1 embedded schema beats L3 heuristics, because
    typed fields a site published on purpose beat text we inferred.

    ARTICLE sits above LIST deliberately. Consecutive paragraphs repeat as
    cleanly as list rows, so several prose pages are detectable both ways;
    running the better-validated layer first keeps the Phase 2a result
    stable and makes the Phase 2b delta cleanly attributable.

    JSON-LD that is only site chrome -- Organization, WebSite,
    BreadcrumbList and friends, which nearly every homepage ships -- does
    not count as a hit. It says the site does structured data; it says
    nothing about this page. Such a page falls through to the checks
    below, the same as if it had carried no JSON-LD at all.
    """
    if len(page) < MIN_REAL_PAGE:
        return "BLOCKED"
    if jsonld and not is_boilerplate_only(types_of(jsonld)):
        return "JSONLD"
    if article:
        return "ARTICLE"
    if listing:
        return "LIST"
    if og.get("og:title"):
        return "OG_ONLY"
    return "NOTHING"
