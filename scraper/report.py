"""The table, the counts, and the number this whole phase exists to produce."""

from .classify import BUCKETS
from .urls import group_of

_COLUMNS = (("GRP", 3), ("BUCKET", 9), ("BYTES", 9), ("SCHEMA TYPES / ARTICLE", 34), ("TITLE", 44))


def _fit(value: str, width: int) -> str:
    value = value or ""
    if len(value) > width:
        value = value[: width - 1] + "…"
    return value.ljust(width)


def _row(record: dict) -> str:
    bucket = record["bucket"]
    byte_count = record.get("html_bytes")
    size = f"{byte_count:,}" if byte_count is not None else "-"
    article = record.get("article")
    listing = record.get("listing")
    if record["bucket"] == "ARTICLE" and article:
        types = f"{article['chars']:,} chars, {article['link_density']:.0%} links"
    elif record["bucket"] == "LIST" and listing:
        types = f"{listing['count']} items, {listing['median_chars']} ch median"
    else:
        types = ", ".join(record.get("schema_types") or []) or "-"
    trailing = record.get("title") or record.get("note") or "-"
    cells = (group_of(record["url"]), bucket, size, types, trailing)
    return "  ".join(_fit(str(c), w) for c, (_, w) in zip(cells, _COLUMNS)).rstrip()


def report(results: list[dict]) -> None:
    """Print the table, the per-bucket counts, and the baseline."""
    header = "  ".join(name.ljust(width) for name, width in _COLUMNS).rstrip()
    print()
    print(header)
    print("-" * len(header))
    for record in results:
        print(_row(record))
        print(f"     {record['url']}")

    counts = {bucket: 0 for bucket in BUCKETS}
    for record in results:
        counts[record["bucket"]] = counts.get(record["bucket"], 0) + 1

    total = len(results)
    print()
    print("BUCKETS")
    for bucket in BUCKETS:
        print(f"  {bucket:<9} {counts[bucket]:>3}")

    scored = counts["JSONLD"] + counts["ARTICLE"] + counts["LIST"]

    print()
    print(f"  BASELINE   {scored}/{total}  ({_pct(scored, total)}%)")
    print("             sites that gave us real data about the page")
    print(
        f"             L1 schema {counts['JSONLD']}, "
        f"L3 article {counts['ARTICLE']}, L3 list {counts['LIST']}"
    )

    chrome = sum(1 for r in results if r.get("boilerplate_only"))
    if chrome:
        print()
        print(
            f"  {chrome} site(s) published only generic site-wide JSON-LD "
            "(Organization/WebSite and friends), which does not count."
        )


def _pct(part: int, whole: int) -> int:
    return round(100 * part / whole) if whole else 0
