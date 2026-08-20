# PLAN.md — Generic URL → JSON scraper

## 1. What we're building

A service where a user pastes **any publicly accessible URL** (no sign-in
required) and gets back **structured JSON** describing that page.

One pipeline for every URL. Not per-site scrapers.

**Infrastructure constraint:** Bright Data only. Web Unlocker for fetching,
Browser API for escalation later. No other proxy or scraping vendor.

**Success target:** ~80% of pasted URLs return usable structured data,
consistently. "Consistently" matters as much as the number — the same URL
must produce the same JSON tomorrow.

---

## 2. Why the obvious approach is wrong

The instinct is "fetch HTML, hand it to an LLM, ask for JSON." That lands
around 65%, costs a lot per request, and is non-deterministic — the same page
yields different fields on different runs.

The actual insight this project is built on:

> **Most real websites already publish clean structured data**, because Google
> requires it for rich search results. E-commerce, news, recipes, jobs, events,
> and video sites ship `<script type="application/ld+json">` blocks containing
> schema.org objects with typed fields already filled in.

So the LLM is the **last** resort, not the first. And when it does run, it
should emit **selectors that get cached and reused**, not values — a compiler
that runs once per site template, not an interpreter that runs per request.

---

## 3. Target architecture (the full flow)

This is the destination. Do **not** build all of it now — see section 4.

```
Any public URL
      │
      ▼
┌─────────────────────────────────────────────┐
│ FETCH — Bright Data                         │
│   Web Unlocker (default, cheap)             │
│   escalate to Browser API when the page      │
│   is an empty JS shell or needs interaction  │
└─────────────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────────┐
│ RECIPE CACHE LOOKUP                         │
│   key = domain + template_fingerprint        │
│   fingerprint = hash of DOM skeleton with    │
│   all text and attribute values stripped     │
│   hit → apply cached selectors, skip below   │
└─────────────────────────────────────────────┘
      │ miss
      ▼
┌─────────────────────────────────────────────┐
│ EXTRACTION CASCADE (stop at first success)  │
│                                              │
│  L1  Embedded schema                         │
│      JSON-LD, microdata, RDFa, OG tags       │
│      ← biggest single win, build first       │
│                                              │
│  L2  App state + hidden JSON APIs            │
│      __NEXT_DATA__, __NUXT__, Apollo state,  │
│      Shopify /products/x.json, XHR capture   │
│                                              │
│  L3  Structural heuristics                   │
│      readability for articles,               │
│      repeated-DOM-block detection for lists  │
│                                              │
│  L4  LLM → selectors (last resort)           │
│      compressed DOM in, selector map out,    │
│      result written to the recipe cache      │
└─────────────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────────┐
│ VALIDATE + SCORE                            │
│   type checks, per-field confidence,         │
│   LLM values verified verbatim against page  │
│   success → write recipe back to cache       │
└─────────────────────────────────────────────┘
      │
      ▼
  JSON envelope
```

**Output envelope** (final shape, phases 2+):

```json
{
  "url": "...",
  "final_url": "...",
  "fetched_at": "...",
  "status": "ok | partial | failed",
  "page_type": "product",
  "confidence": 0.87,
  "extraction": { "strategy": "jsonld", "layers_tried": [...] },
  "data": { },
  "field_confidence": { "price": 0.95 },
  "raw": { "title": "...", "og": {}, "markdown": "..." }
}
```

`raw` is always populated. Even total extraction failure then returns
something useful.

---

## 4. Phase roadmap

| Phase | Scope | Status |
|-------|-------|--------|
| **1** | Baseline harness — L1 only, measured against a fixed URL set | **← build this** |
| 2 | Add L3 (readability + repeated blocks), re-measure | not started |
| 3 | Recipe cache + template fingerprint | not started |
| 4 | L2 app state, L4 LLM fallback, Browser API escalation | not started |

Each phase ends with a number written into `PROGRESS.md`. No phase starts
before the previous phase's number exists.

---

## 5. PHASE 1 — the only thing to build right now

### Goal

Find out how far L1 alone gets us, against a fixed set of 20 URLs. That
number is the baseline every later phase is measured against.

This phase produces **a measurement**, not a product. Resist the urge to make
it good.

### Repo layout

```
.
├── PLAN.md
├── PROGRESS.md
├── requirements.txt
├── .env.example
├── README.md
└── scraper/
    ├── __init__.py
    ├── __main__.py      CLI entry
    ├── urls.py          the fixed test set
    ├── fetcher.py       Bright Data call
    ├── extract.py       JSON-LD + OG + title
    ├── classify.py      bucket assignment
    ├── runner.py        orchestration
    └── report.py        table + summary
```

### Module contracts

**`fetcher.py`**
```python
def fetch(url: str) -> str
    """POST to https://api.brightdata.com/request with
    {"zone": ZONE, "url": url, "format": "raw"}.
    Returns raw HTML. Raises on any failure — the caller handles it."""
```
Reads `BRIGHTDATA_TOKEN` and `BRIGHTDATA_ZONE` from the environment.
Timeout 90s.

**`extract.py`**
```python
def find_jsonld(page: str) -> list[dict]
    """Every JSON-LD object on the page that declares an @type.
    Must handle three shapes: a bare dict, a list of dicts, and a dict
    wrapping an @graph list. Flatten all three into one flat list.
    Malformed JSON-LD is common — skip unparseable blocks, never raise."""

def find_og(page: str) -> dict[str, str]
    """Flat dict of og:* and twitter:* meta tags. HTML-unescape values."""

def find_title(page: str) -> str | None
    """Contents of <title>."""

def types_of(objects: list[dict]) -> list[str]
    """Sorted unique @type names. @type may itself be a list."""
```

Regex is acceptable here. Do not add a parsing library in this phase.

**`classify.py`**
```python
def classify(page: str, jsonld: list, og: dict) -> str
    """Exactly one of:
       BLOCKED   len(page) < 5000        block page or empty JS shell
       JSONLD    jsonld is non-empty
       OG_ONLY   og has og:title
       NOTHING   none of the above
    Checked in that order."""
```

`ERROR` is assigned by `runner.py` when `fetch` raises. It is not
`classify`'s job.

**`runner.py`**
```python
def scrape(url: str) -> dict
    """One URL end to end. Never raises. On fetch failure returns
    {"url": ..., "bucket": "ERROR", "note": <trimmed exception>}."""

def run(urls: list[str]) -> list[dict]
    """Sequential, 1.5s sleep between requests. Prints progress per URL."""
```

Result record on success:
```python
{
  "url": str,
  "bucket": str,
  "html_bytes": int,
  "schema_types": list[str],
  "title": str | None,
  "description": str | None,
  "image": str | None,
  "jsonld": list[dict],
}
```

**`report.py`**

Prints a per-URL table, then counts per bucket, then the headline:

```
  BASELINE   13/20  (65% usable)
```

where usable = `JSONLD + OG_ONLY`.

### CLI

```bash
python -m scraper                          # all 20
python -m scraper --url https://example.com
python -m scraper --group A                # A, B, or C
python -m scraper --out results.json       # default results.json
```

Exit with a clear message if `BRIGHTDATA_TOKEN` is unset.

### The test set (`urls.py`)

Fixed list of `(group, url)` tuples. Do not add, remove, or reorder without
noting it in `PROGRESS.md` — the set is the measuring stick.

**Group A — structured data expected (7)**
- `https://www.imdb.com/title/tt0111161/`
- `https://www.goodreads.com/book/show/3735293-clean-code`
- `https://www.allrecipes.com/recipe/16354/easy-meatloaf/`
- `https://www.amazon.in/dp/B0CHX1W1XY`
- `https://stackoverflow.com/questions/11227809/why-is-processing-a-sorted-array-faster-than-processing-an-unsorted-array`
- `https://www.youtube.com/watch?v=dQw4w9WgXcQ`
- `https://www.thehindu.com/`

**Group B — probably OG tags only (7)**
- `https://en.wikipedia.org/wiki/Web_scraping`
- `https://github.com/scrapy/scrapy`
- `https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/403`
- `https://peps.python.org/pep-0008/`
- `https://simonwillison.net/`
- `https://news.ycombinator.com/item?id=1`
- `https://www.reddit.com/r/webscraping/`

**Group C — expected to be hard (6)**
- `https://news.ycombinator.com/`
- `https://www.tn.gov.in/`
- `https://www.flipkart.com/`
- `https://www.naukri.com/python-jobs`
- `https://www.myntra.com/tshirts`
- `https://x.com/elonmusk`

Deep links rot. If one returns 404, swap in any live page from the same
site and note the swap. The site is what's being tested, not the exact page.

### Acceptance criteria

- [ ] `python -m scraper` completes all 20 URLs without crashing
- [ ] A single failing URL never aborts the run
- [ ] Every URL lands in exactly one of the five buckets
- [ ] Table + bucket counts + baseline percentage printed
- [ ] `results.json` written with the full record per URL
- [ ] `--url` and `--group` both work
- [ ] The baseline number is written into `PROGRESS.md`

---

## 6. Guardrails — do NOT build these in Phase 1

Listed because each one is a tempting and wrong next step:

- **No LLM calls.** Not as a fallback, not "just for the hard ones."
- **No caching, no database, no recipe store.** That's Phase 3.
- **No Browser API / Playwright / Puppeteer.** Unlocker only.
- **No readability, trafilatura, or repeated-block detection.** That's Phase 2.
- **No page-type classification.** Five buckets, nothing finer.
- **No FastAPI, no web UI, no endpoints.** CLI only.
- **No async, no threads, no concurrency.** Sequential with a sleep.
- **No dependency except `requests`.** No BeautifulSoup, lxml, or selectolax.
- **No per-domain special cases.** If Flipkart fails, it fails. Special-casing
  a domain to make the number look better destroys the measurement, which is
  the entire point of this phase.

If a URL fails, the correct response is to record the failure, not fix it.

---

## 7. Environment

```
Python 3.11+
pip install requests
```

`.env.example`:
```
BRIGHTDATA_TOKEN=
BRIGHTDATA_ZONE=unblocker
```

`BRIGHTDATA_ZONE` must match the zone name in the Bright Data dashboard.
Wrong zone name is the most common first-run failure — if every URL comes
back `ERROR`, check this before anything else.

---

## 8. Working conventions

- Small commits, roughly one per module.
- Update `PROGRESS.md` at the end of each work session: what was built, what
  the numbers were, what's blocked, what's next.
- `PROGRESS.md` is the handoff surface between tools. Assume the next session
  has no memory of this one.

`PROGRESS.md` entry format:

```markdown
## <date> — Phase 1

**Built:** ...
**Baseline:** JSONLD n, OG_ONLY n, NOTHING n, BLOCKED n, ERROR n → n/20 (n%)
**Surprises:** ...
**Blocked on:** ...
**Next:** ...
```

---

## 9. Definition of done for Phase 1

A number in `PROGRESS.md`, plus a short note on **which sites failed and how
they failed** — blocked vs. no structured data vs. empty shell.

The failure pattern determines what Phase 2 actually is. If most misses are
`BLOCKED`, the next work is fetching. If most are `NOTHING`, the next work is
extraction heuristics. Don't decide Phase 2 before that data exists.
