"""L1 extraction: embedded schema only. JSON-LD, OpenGraph, <title>.

Regex, deliberately. A real parser is a Phase 2 conversation -- for a
baseline measurement the failure modes of regex are acceptable and the
dependency list stays at one entry.
"""

import html
import json
import re

_JSONLD_RE = re.compile(
    r"""<script\b[^>]*\btype\s*=\s*["']?application/ld\+json["']?[^>]*>(.*?)</script\s*>""",
    re.I | re.S,
)
_META_RE = re.compile(r"<meta\b[^>]*>", re.I)
_ATTR_RE = re.compile(
    r"""\b(property|name|content)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""",
    re.I,
)
_TITLE_RE = re.compile(r"<title\b[^>]*>(.*?)</title\s*>", re.I | re.S)
_WS_RE = re.compile(r"\s+")

# JSON-LD types that nearly every page ships as chrome. Their presence
# means the site does structured data; it does not mean this page's
# content was extracted. Tracked so the baseline is not inflated by them.
BOILERPLATE_TYPES = frozenset(
    {
        "BreadcrumbList",
        "CollectionPage",
        "ImageObject",
        "ListItem",
        "Organization",
        "SearchAction",
        "SiteNavigationElement",
        "WebPage",
        "WebSite",
    }
)


def _clean(value: str) -> str:
    return _WS_RE.sub(" ", html.unescape(value)).strip()


def _flatten(node: object, out: list[dict]) -> None:
    """Walk the three shapes JSON-LD arrives in into one flat list.

    A bare object, a list of objects, or an object wrapping @graph -- and
    the nested combinations of those, which are common enough to matter.
    """
    if isinstance(node, list):
        for item in node:
            _flatten(item, out)
        return
    if not isinstance(node, dict):
        return
    graph = node.get("@graph")
    if graph is not None:
        _flatten(graph, out)
    if node.get("@type") is not None:
        out.append(node)


def find_jsonld(page: str) -> list[dict]:
    """Every JSON-LD object on the page that declares an @type.

    Malformed JSON-LD is common in the wild. Unparseable blocks are
    skipped; this never raises.
    """
    objects: list[dict] = []
    for block in _JSONLD_RE.findall(page):
        text = _unwrap(block)
        if not text:
            continue
        try:
            payload = json.loads(text)
        except ValueError:
            continue
        _flatten(payload, objects)
    return objects


# Comment and CDATA guards that CMSes wrap around script payloads. The
# JSON inside them is valid; the wrapper is what json.loads chokes on.
_PREFIXES = ("<!--", "/*<![CDATA[*/", "//<![CDATA[", "<![CDATA[")
_SUFFIXES = ("-->", "/*]]>*/", "//]]>", "]]>")


def _unwrap(block: str) -> str:
    """Peel comment and CDATA guards off a script body."""
    text = block.strip()
    changed = True
    while changed:
        changed = False
        for prefix in _PREFIXES:
            if text.startswith(prefix):
                text = text[len(prefix) :].strip()
                changed = True
        for suffix in _SUFFIXES:
            if text.endswith(suffix):
                text = text[: -len(suffix)].strip()
                changed = True
    return text


def find_og(page: str) -> dict[str, str]:
    """Flat dict of og:* and twitter:* meta tags, HTML-unescaped."""
    found: dict[str, str] = {}
    for tag in _META_RE.findall(page):
        key = None
        content = None
        for name, dq, sq, bare in _ATTR_RE.findall(tag):
            value = dq or sq or bare
            lowered = name.lower()
            if lowered in ("property", "name"):
                candidate = value.strip().lower()
                if candidate.startswith(("og:", "twitter:")):
                    key = candidate
            elif lowered == "content":
                content = value
        if key and content is not None and key not in found:
            found[key] = _clean(content)
    return found


def find_title(page: str) -> str | None:
    """Contents of <title>, or None when there isn't one."""
    match = _TITLE_RE.search(page)
    if not match:
        return None
    title = _clean(match.group(1))
    return title or None


def types_of(objects: list[dict]) -> list[str]:
    """Sorted unique @type names. @type may itself be a list."""
    names: set[str] = set()
    for obj in objects:
        declared = obj.get("@type")
        if isinstance(declared, str):
            names.add(declared)
        elif isinstance(declared, list):
            names.update(t for t in declared if isinstance(t, str))
    return sorted(names)


def is_boilerplate_only(types: list[str]) -> bool:
    """True when the page's JSON-LD is all site chrome and no page content."""
    return bool(types) and all(t in BOILERPLATE_TYPES for t in types)


def summarise(page: str, jsonld: list[dict], og: dict[str, str]) -> dict:
    """Title, description and image, preferring OG and falling back to JSON-LD.

    OG first because it is a flat string by construction; JSON-LD carries
    the same three fields but in shapes that need unwrapping.
    """
    title = og.get("og:title") or og.get("twitter:title") or find_title(page)
    description = og.get("og:description") or og.get("twitter:description")
    image = og.get("og:image") or og.get("twitter:image")

    for obj in jsonld:
        if title and description and image:
            break
        title = title or _as_text(obj.get("name") or obj.get("headline"))
        description = description or _as_text(obj.get("description"))
        image = image or _as_url(obj.get("image") or obj.get("thumbnailUrl"))

    return {"title": title, "description": description, "image": image}


def _as_text(value: object) -> str | None:
    if isinstance(value, str) and value.strip():
        return _clean(value)
    if isinstance(value, list):
        for item in value:
            text = _as_text(item)
            if text:
                return text
    return None


def _as_url(value: object) -> str | None:
    """Unwrap the shapes an ImageObject arrives in."""
    if isinstance(value, str) and value.strip():
        return value.strip()
    if isinstance(value, dict):
        return _as_url(value.get("url") or value.get("contentUrl"))
    if isinstance(value, list):
        for item in value:
            url = _as_url(item)
            if url:
                return url
    return None
