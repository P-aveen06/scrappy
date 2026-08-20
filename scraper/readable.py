"""L3 structural heuristics: pull article text out of a prose page.

Runs only when L1 found nothing usable. The job here is not to extract
fields -- it is to answer "is this page an article, and if so what does it
say". Products, prices and ratings are L1's business.
"""

import re

from bs4 import BeautifulSoup
from readability import Document

# Below this, whatever readability found is a caption or a stub, not a
# page worth calling an article.
MIN_TEXT_CHARS = 500

# Fraction of characters sitting inside <a> tags. Articles quote and
# explain; listing pages are almost entirely links. This is the guard that
# keeps Hacker News and a jobs board out of the article bucket -- without
# it, "readability returned some text" would count them as wins and the
# number would inflate exactly the way boilerplate JSON-LD inflated it.
MAX_LINK_DENSITY = 0.30

# Prose is made of sentences. Navigation chrome, tag clouds and repeated
# widgets clear the character count without ever ending a thought, so
# readability will hand back a comfortable-looking blob of junk. Requiring
# a few sentence endings costs nothing and rejects it.
MIN_SENTENCES = 3

_WS_RE = re.compile(r"\s+")
_SENTENCE_RE = re.compile(r"[.!?](?:\s|$)")


def _text_of(node) -> str:
    return _WS_RE.sub(" ", node.get_text(" ", strip=True)).strip()


def link_density(soup: BeautifulSoup) -> float:
    """Share of the visible characters that live inside links."""
    total = len(_text_of(soup))
    if not total:
        return 1.0
    linked = sum(len(_text_of(a)) for a in soup.find_all("a"))
    return min(linked / total, 1.0)


def analyse(page: str) -> dict:
    """What readability found and whether it survived the guards.

    Always returns a verdict, so a rejection can be read back later with
    the reason and the numbers behind it. Never raises -- readability is
    happy to choke on a malformed document and a failed extraction is a
    result, not a crash.
    """
    try:
        summary_html = Document(page).summary()
    except Exception as exc:  # noqa: BLE001 -- a page we cannot read is a miss
        return {"ok": False, "reason": f"readability failed: {type(exc).__name__}"}
    if not summary_html:
        return {"ok": False, "reason": "readability returned nothing"}

    soup = BeautifulSoup(summary_html, "html.parser")
    text = _text_of(soup)
    density = link_density(soup)
    sentences = len(_SENTENCE_RE.findall(text))
    stats = {
        "chars": len(text),
        "sentences": sentences,
        "link_density": round(density, 3),
    }

    if len(text) < MIN_TEXT_CHARS:
        return {"ok": False, "reason": f"only {len(text)} chars", **stats}
    if density > MAX_LINK_DENSITY:
        return {"ok": False, "reason": f"link density {density:.0%}", **stats}
    if sentences < MIN_SENTENCES:
        return {"ok": False, "reason": f"only {sentences} sentences", **stats}

    return {"ok": True, "reason": "", "text": text, **stats}


def find_article(page: str) -> dict | None:
    """The page's article text, or None when it is not a prose page."""
    verdict = analyse(page)
    if not verdict["ok"]:
        return None
    return {k: v for k, v in verdict.items() if k not in ("ok", "reason")}
