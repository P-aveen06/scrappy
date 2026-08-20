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


def find_article(page: str) -> dict | None:
    """The page's article text, or None when it is not a prose page.

    Never raises -- readability is happy to choke on a malformed document
    and a failed extraction is a result, not a crash.
    """
    try:
        summary_html = Document(page).summary()
    except Exception:  # noqa: BLE001 -- a page we cannot read is just a miss
        return None
    if not summary_html:
        return None

    soup = BeautifulSoup(summary_html, "html.parser")
    text = _text_of(soup)
    if len(text) < MIN_TEXT_CHARS:
        return None

    density = link_density(soup)
    if density > MAX_LINK_DENSITY:
        return None

    sentences = len(_SENTENCE_RE.findall(text))
    if sentences < MIN_SENTENCES:
        return None

    return {
        "text": text,
        "chars": len(text),
        "sentences": sentences,
        "link_density": round(density, 3),
    }
