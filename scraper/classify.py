"""Bucket assignment. Four buckets here; runner.py adds the fifth (ERROR)."""

BUCKETS = ("JSONLD", "OG_ONLY", "NOTHING", "BLOCKED", "ERROR")

# Below this, a response is a block page or an empty JS shell rather than
# a document. Crude on purpose -- see PROGRESS.md for where it misfires.
MIN_REAL_PAGE = 5000


def classify(page: str, jsonld: list, og: dict) -> str:
    """Exactly one bucket, checked in this order."""
    if len(page) < MIN_REAL_PAGE:
        return "BLOCKED"
    if jsonld:
        return "JSONLD"
    if og.get("og:title"):
        return "OG_ONLY"
    return "NOTHING"
