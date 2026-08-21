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
python -m scraper --file mylist.txt            # your own list, one URL per line
```

`--file` is for exploring a wider sample. Keep the fixed 15 as they are --
that set is the measuring stick, and it only stays comparable run to run if
it does not change.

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
| `JSONLD` | page-level JSON-LD was found (L1) |
| `OG_ONLY` | no JSON-LD, but an `og:title` is present |
| `ARTICLE` | no usable schema, but readability found real prose (L3) |
| `LIST` | no schema and no article, but a repeated item shape was found (L3) |
| `NOTHING` | a real page, no embedded schema and no article |
| `BLOCKED` | response under 5 KB — block page or empty JS shell |
| `ERROR` | the fetch itself failed |

## The score

```
  BASELINE   5/15  (33%)
             sites that gave us real data about the page
             L1 schema 5, L3 article 4, L3 list 0
```

The cascade stops at the first layer that works: a site's own typed fields
beat text we inferred, and prose extraction runs before list detection.
Consecutive paragraphs repeat as cleanly as list rows, so several pages are
detectable both ways and the order decides which wins.

One number, one rule: **count the sites we got real page data out of** --
the `JSONLD`, `ARTICLE` and `LIST` buckets. Either a site handed us typed fields
(a recipe with ingredients, a product with a price) or we recovered the
article text ourselves.

Everything else is a miss, including `OG_ONLY`. A link preview is a title,
a description and a picture; it is not data about the thing on the page,
and it is not what this project is trying to produce.

One wrinkle worth knowing about, handled inside `classify`: nearly every
homepage ships JSON-LD that only says "this is a website, run by an
organisation, here is the search box" -- `Organization`, `WebSite`,
`BreadcrumbList`. That is a business card, not page content. A page whose
JSON-LD is *only* those types does not count as a `JSONLD` hit; it falls
through to the checks below it, exactly as if it had shipped none. The
report prints a count of how often that happened.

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
