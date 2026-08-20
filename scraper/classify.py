"""Bucket assignment. Four buckets here; runner.py adds the fifth (ERROR)."""

from .extract import is_boilerplate_only, types_of

BUCKETS = ("JSONLD", "OG_ONLY", "NOTHING", "BLOCKED", "ERROR")

# Below this, a response is a block page or an empty JS shell rather than
# a document. Crude on purpose -- see PROGRESS.md for where it misfires.
MIN_REAL_PAGE = 5000


def classify(page: str, jsonld: list, og: dict) -> str:
    """Exactly one bucket, checked in this order.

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
    if og.get("og:title"):
        return "OG_ONLY"
    return "NOTHING"
