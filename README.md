# scrappy

Paste any public URL, get structured JSON back. One pipeline for every URL,
not per-site scrapers. See [PLAN.md](PLAN.md) for the full design and the
phase roadmap.

**Current state: Phase 1** — a baseline harness, not a product. It fetches a
fixed set of 15 URLs through Bright Data's Web Unlocker, tries embedded
schema extraction (L1) only, and reports how far that alone gets us. The
number it prints is what every later phase is measured against.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env      # fill in your Bright Data token and zone
set -a; source .env; set +a
```

There is no `.env` auto-loading — the only dependency is `requests`, by
design. Export the variables yourself as shown above.

`BRIGHTDATA_ZONE` must match the zone name in your Bright Data dashboard.
A wrong zone name is the most common first-run failure: if every URL comes
back `ERROR`, check that before anything else.

## Usage

```bash
python -m scraper                              # all 15 URLs
python -m scraper --url https://example.com    # one URL
python -m scraper --group A                    # A, B, or C
python -m scraper --out results.json           # default results.json
python -m scraper --save-html html/            # keep the fetched HTML
```

A run takes roughly ninety seconds — requests are sequential with a 1.5s sleep
between them, deliberately.

## What is not in the test set

Sites Bright Data already ships a dedicated Web Scraper API for are
excluded — `amazon.in`, `youtube.com`, `reddit.com`, `flipkart.com`,
`x.com`. Those would be routed to the dedicated endpoint rather than
through this pipeline, so measuring them here tells us nothing.

This makes the set easier than the open web. The baseline it produces is
the number for **URLs the generic pipeline is responsible for**, not for
any URL a user might paste — the two are not the same figure and should
not be compared to each other.

## Buckets

Every URL lands in exactly one:

| Bucket | Meaning |
|--------|---------|
| `JSONLD` | JSON-LD objects with an `@type` were found |
| `OG_ONLY` | no JSON-LD, but an `og:title` is present |
| `NOTHING` | a real page, no embedded schema of either kind |
| `BLOCKED` | response under 5 KB — block page or empty JS shell |
| `ERROR` | the fetch itself failed |

## The two numbers

```
  RICH       7/15  (47% page-level JSON-LD)
  BASELINE  11/15  (73% usable)
```

`BASELINE` is `JSONLD + OG_ONLY`, the definition PLAN.md sets. But OG tags
are a link preview — title, description, image — not structured data about
the page, and six of the fifteen URLs were chosen expecting OG only. So
`BASELINE` alone reads high against the project's 80% goal.

`RICH` counts pages whose JSON-LD carried actual page content. It excludes
hits marked `*` in the table, where the only types present were site chrome
(`Organization`, `WebSite`, `BreadcrumbList` and friends) — common on
homepages, and worth nothing to an extractor.

`RICH` is the number Phase 2 has to move.

## Layout

```
scraper/
├── __main__.py   CLI entry
├── urls.py       the fixed test set
├── fetcher.py    Bright Data call
├── extract.py    JSON-LD + OG + title
├── classify.py   bucket assignment
├── runner.py     orchestration
└── report.py     table + summary
```
