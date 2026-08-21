"""Fetching, via Bright Data Web Unlocker. Nothing else."""

import json
import os
import time

import requests

API = "https://api.brightdata.com/request"
TIMEOUT = 90
RETRY_SLEEP = 2.0


class FetchError(RuntimeError):
    """Anything that stopped us getting HTML back."""


def _credentials() -> tuple[str, str]:
    token = os.environ.get("BRIGHTDATA_TOKEN", "").strip()
    zone = os.environ.get("BRIGHTDATA_ZONE", "").strip() or "web_unlocker1"
    if not token:
        raise FetchError("BRIGHTDATA_TOKEN is not set")
    return token, zone


def fetch(url: str) -> str:
    """Raw HTML for one URL. Raises FetchError on any failure.

    Retries once, and only on an empty body. Every other failure is
    surfaced to the caller unchanged -- no fallback, no placeholder.
    """
    try:
        return _fetch_once(url)
    except FetchError as first:
        if "empty response body" not in str(first):
            raise
    # Empty 200s are demonstrably transient: stackoverflow returned 0 bytes
    # then 2.2 MB, myntra 1.8 MB then 0 bytes, on unchanged URLs. Left
    # unretried they move the headline by a point per occurrence while the
    # extraction layers underneath are bit-for-bit identical, which makes
    # the score measure Bright Data's luck rather than this code.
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
    # An empty 200 is not a block page, it is a fetch that did not happen.
    # Letting it through would bucket as BLOCKED on the size check and
    # read as "the site refused us", pointing at the wrong problem.
    if not body.strip():
        raise FetchError("empty response body (HTTP 200, 0 bytes)")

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
