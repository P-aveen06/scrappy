"""L3 structural heuristics, part two: pull items out of a listing page.

Readability looks for one article, so a page that is fifty small things
defeats it entirely. But a listing page is generated from a loop, and that
leaves a signature: the same HTML shape, repeated, with different words in
it. Find the shape that repeats and each repetition is one item.

Nothing here is site-specific. The page never says "these are the jobs" --
it is inferred from structure alone.
"""

import re
import statistics

from bs4 import BeautifulSoup

# Navigation menus, footer link groups, breadcrumb trails and ad slots all
# repeat too, so a bare "this shape occurs N times" would call every one of
# them a listing. These three guards are what separate content from chrome.
MIN_ITEMS = 5           # fewer repetitions than this is a menu, not a list
MIN_MEDIAN_CHARS = 25   # nav items are short: "Home", "About", "Sign in"
MIN_TOTAL_CHARS = 500   # the group has to be a real share of the page

# A listing entry is a thing you can go to -- a story, a job, a product.
# Consecutive paragraphs of an article repeat just as cleanly as list rows
# and clear every size guard above, so without this an essay reads as a
# ten-item list. Found by testing, not by design.
MIN_LINKED_RATIO = 0.5

# Emitted per item; more than this is a wall of text, not a list entry.
MAX_ITEM_CHARS = 2000

_WS_RE = re.compile(r"\s+")
_SKIP_TAGS = ("script", "style", "noscript", "template", "svg")

# Regions the document itself declares to be chrome. A navigation
# mega-menu is large, link-dense and perfectly repetitive, so it clears
# every size and link guard below and then wins the most-text ranking on
# any page whose real content is not uniformly shaped -- github's five
# "items" were Platform / Solutions / Resources / Open Source /
# Enterprise. Position is the signal the size heuristics cannot supply,
# and the page states it in its own markup.
_CHROME_TAGS = ("nav", "header", "footer")
_CHROME_ROLES = ("navigation", "banner", "contentinfo", "search")


def _text_of(node) -> str:
    return _WS_RE.sub(" ", node.get_text(" ", strip=True)).strip()


def _signature(el) -> str:
    """A shape fingerprint: what tag, what classes, what shape of children.

    Words are deliberately absent -- two list rows differ in their text and
    must still fingerprint identically.
    """
    classes = " ".join(sorted(el.get("class", [])))
    kids = ",".join(c.name for c in el.find_all(recursive=False))
    return f"{el.name}|{classes}|{kids}"


def _candidates(soup):
    """Every group of same-shaped siblings big enough to be a listing."""
    for parent in soup.find_all(True):
        children = parent.find_all(recursive=False)
        if len(children) < MIN_ITEMS:
            continue
        groups: dict[str, list] = {}
        for child in children:
            groups.setdefault(_signature(child), []).append(child)
        for signature, items in groups.items():
            if len(items) >= MIN_ITEMS:
                yield signature, items


def _describe(el) -> dict:
    """One list item: its text, and the links it points at."""
    links = []
    for anchor in el.find_all("a", href=True):
        label = _text_of(anchor)
        if label:
            links.append({"text": label[:200], "href": anchor["href"]})
    return {"text": _text_of(el)[:MAX_ITEM_CHARS], "links": links[:10]}


def analyse(page: str) -> dict:
    """The page's repeated-item group and whether it survived the guards.

    Always returns a verdict, so a rejection can be read back later with
    the numbers behind it. Never raises.
    """
    try:
        soup = BeautifulSoup(page, "html.parser")
    except Exception as exc:  # noqa: BLE001 -- an unparseable page is a miss
        return {"ok": False, "reason": f"parse failed: {type(exc).__name__}"}

    for tag in soup.find_all(_SKIP_TAGS):
        tag.decompose()
    for tag in soup.find_all(_CHROME_TAGS):
        tag.decompose()
    for tag in soup.find_all(attrs={"role": _CHROME_ROLES}):
        tag.decompose()

    best = None
    for signature, items in _candidates(soup):
        lengths = [len(_text_of(i)) for i in items]
        total = sum(lengths)
        linked = sum(1 for i in items if i.find("a", href=True))
        stats = {
            "signature": signature,
            "count": len(items),
            "median_chars": int(statistics.median(lengths)),
            "total_chars": total,
            "linked_ratio": round(linked / len(items), 2),
        }
        # Rank on total text: among competing repeated shapes, the one
        # carrying the most words is the content and the rest are chrome.
        if best is None or total > best[0]["total_chars"]:
            best = (stats, items)

    if best is None:
        return {"ok": False, "reason": f"no shape repeated {MIN_ITEMS}+ times"}

    stats, items = best
    if stats["median_chars"] < MIN_MEDIAN_CHARS:
        return {"ok": False, "reason": f"items too short ({stats['median_chars']} chars)", **stats}
    if stats["total_chars"] < MIN_TOTAL_CHARS:
        return {"ok": False, "reason": f"only {stats['total_chars']} chars total", **stats}
    if stats["linked_ratio"] < MIN_LINKED_RATIO:
        return {"ok": False, "reason": f"only {stats['linked_ratio']:.0%} of items link out", **stats}

    return {"ok": True, "reason": "", "items": [_describe(i) for i in items], **stats}


def find_list(page: str) -> dict | None:
    """The page's repeated items, or None when it is not a listing page."""
    verdict = analyse(page)
    if not verdict["ok"]:
        return None
    return {k: v for k, v in verdict.items() if k not in ("ok", "reason")}
