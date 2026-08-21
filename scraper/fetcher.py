"""Fetching, via Bright Data Web Unlocker. Nothing else."""

import json
import os
import time

import requests

API = "https://api.brightdata.com/request"
TIMEOUT = 90
RETRY_SLEEP = 2.0

# No real document comes back this small. Anything under it is the
# Unlocker failing to fetch, whatever shape the failure takes -- and it
# takes more than one: 0 bytes on stackoverflow and tn.gov.in, 77 bytes on
# myntra. The smallest genuine page in the fixed set is 6,533 bytes, so
# this sits an order of magnitude clear of anything real.
MIN_PLAUSIBLE_BYTES = 500


class FetchError(RuntimeError):
    """Anything that stopped us getting HTML back."""


class TransientFetchError(FetchError):
    """A failure worth one retry: the Unlocker returned no usable page."""


def _credentials() -> tuple[str, str]:
    token = os.environ.get("BRIGHTDATA_TOKEN", "").strip()
    zone = os.environ.get("BRIGHTDATA_ZONE", "").strip() or "web_unlocker1"
    if not token:
        raise FetchError("BRIGHTDATA_TOKEN is not set")
    return token, zone


def fetch(url: str) -> str:
    """Raw HTML for one URL. Raises FetchError on any failure.

    Retries once, and only on a response too small to be a page. Every
    other failure surfaces unchanged -- no fallback, no placeholder.
    """
    try:
        return _fetch_once(url)
    except TransientFetchError:
        pass
    # These are demonstrably transient: stackoverflow returned 0 bytes then
    # 2.2 MB, myntra 1.8 MB then 0 bytes then 1.8 MB then 77 bytes, all on
    # unchanged URLs. Left unretried they move the headline by a point per
    # occurrence while the extraction layers underneath are bit-for-bit
    # identical, making the score measure Bright Data's luck, not this code.
    time.sleep(RETRY_SLEEP)
    return _fetch_once(url)


def _fetch_once(url: str) -> str:
    token, zone = _credentials()
    try:
        resp = requests.post(
            API,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            json={"zone": zone, "url": url, "format": "raw"},
            timeout=TIMEOUT,
        )
    except requests.RequestException as exc:
        raise FetchError(f"{type(exc).__name__}: {exc}") from exc

    if resp.status_code != 200:
        raise FetchError(f"HTTP {resp.status_code}: {resp.text[:200]}")

    body = resp.text
    # A tiny 200 is not a block page -- a block page is tens of KB of
    # challenge HTML. It is a fetch that did not happen. Letting it through
    # buckets as BLOCKED on the size check and reads as "the site refused
    # us", pointing at anti-bot work that is not the problem.
    stripped = body.strip()
    if len(stripped) < MIN_PLAUSIBLE_BYTES:
        preview = " ".join(stripped.split())[:120] or "<empty>"
        raise TransientFetchError(
            f"no page returned (HTTP 200, {len(body)} bytes): {preview}"
        )

    # format=raw still returns a JSON envelope when Bright Data itself
    # rejects the request -- a bad zone name shows up here as HTTP 200.
    if body.lstrip()[:1] == "{":
        try:
            payload = json.loads(body)
        except ValueError:
            return body
        if isinstance(payload, dict) and "error" in payload:
            raise FetchError(f"Bright Data: {payload['error']}")
    return body
