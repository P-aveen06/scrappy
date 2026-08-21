"""One URL end to end, then the whole set. Sequential, with a sleep."""

import pathlib
import re
import time

from . import blocks, extract, readable
from .classify import classify
from .fetcher import fetch

SLEEP_SECONDS = 1.5
_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")


def _slug(url: str) -> str:
    return _UNSAFE.sub("_", url)[:120]


def scrape(url: str, save_html_dir: str | None = None) -> dict:
    """One URL end to end. Never raises.

    A fetch failure is a result, not an exception -- the whole point of
    the run is to count how the failures are distributed.
    """
    try:
        page = fetch(url)
    except Exception as exc:  # noqa: BLE001 -- a failed URL is data, not a crash
        note = " ".join(str(exc).split())[:200]
        return {"url": url, "bucket": "ERROR", "note": note}

    if save_html_dir:
        directory = pathlib.Path(save_html_dir)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / f"{_slug(url)}.html").write_text(page, encoding="utf-8")

    jsonld = extract.find_jsonld(page)
    og = extract.find_og(page)
    types = extract.types_of(jsonld)
    summary = extract.summarise(page, jsonld, og)
    verdict = readable.analyse(page)
    article = readable.find_article(page) if verdict["ok"] else None
    list_verdict = blocks.analyse(page)
    listing = blocks.find_list(page) if list_verdict["ok"] else None

    record = {
        "url": url,
        "bucket": classify(page, jsonld, og, article, listing),
        "html_bytes": len(page),
        "schema_types": types,
        "boilerplate_only": extract.is_boilerplate_only(types),
        "title": summary["title"],
        "description": summary["description"],
        "image": summary["image"],
        "jsonld": jsonld,
    }
    if article:
        # Kept whole in results.json so a miss can be read back without
        # refetching, but trimmed in the printed table.
        record["article"] = article
    else:
        # Why L3 declined, so a miss can be diagnosed without a refetch.
        record["article_reject"] = verdict
    if listing:
        record["listing"] = listing
    else:
        record["listing_reject"] = list_verdict
    return record


def run(urls: list[str], save_html_dir: str | None = None) -> list[dict]:
    """Every URL in order, printing progress as it goes."""
    results = []
    total = len(urls)
    for index, url in enumerate(urls, start=1):
        print(f"[{index}/{total}] {url}", flush=True)
        record = scrape(url, save_html_dir=save_html_dir)
        detail = record.get("note") or f"{record.get('html_bytes', 0):,} bytes"
        print(f"         -> {record['bucket']}  {detail}", flush=True)
        results.append(record)
        if index < total:
            time.sleep(SLEEP_SECONDS)
    return results
