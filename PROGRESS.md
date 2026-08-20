# PROGRESS

Handoff surface between work sessions. Assume the next session has no
memory of this one. Newest entry first.

---

## 2026-08-20 — Test set change

**Changed:** Removed five URLs from the fixed set, 20 → 15. PLAN.md §5
requires set changes to be recorded here, so: the removed entries are

| Removed | Group | Bright Data coverage |
|---|---|---|
| `amazon.in/dp/B0CHX1W1XY` | A | Web Scraper API, confirmed |
| `youtube.com/watch?v=…` | A | Web Scraper API, confirmed |
| `reddit.com/r/webscraping/` | B | Web Scraper API, confirmed |
| `flipkart.com/` | C | dedicated scraper product page, confirmed |
| `x.com/elonmusk` | C | Web Scraper API, confirmed |

**Why:** These sites have a dedicated Bright Data Web Scraper API that
returns structured JSON directly. In production they would be routed to
that endpoint and never reach this pipeline, so measuring the generic
extractor against them produces signal nobody will act on.

**What this does to the number — read before comparing anything:** the
excluded sites are disproportionately the hard ones (aggressive blocking,
JavaScript-heavy). The remaining set is easier than the open web, so the
baseline will read higher without the extractor being any better. PLAN.md
§6 forbids shaping the set to flatter the number; this change is
defensible on routing grounds but has the same arithmetic effect, so the
figure must be labelled for what it is: **the baseline for URLs the
generic pipeline is responsible for, not for any URL a user might paste.**
No pre-change baseline exists to compare against, so nothing is being
invalidated — but no future number should be compared to a 20-URL figure.

Group sizes are now A 5, B 6, C 4. Group C — the hard bucket, and the one
that decides what Phase 2 becomes — is down to four entries, two of which
(`naukri.com`, `myntra.com`) may themselves be Bright Data-covered and
pending removal. If they go, Group C is `news.ycombinator.com/` and
`tn.gov.in/` alone, which is too thin to read a failure pattern from.
**Replace them with uncovered hard sites rather than letting Group C
shrink** — otherwise Phase 2's direction gets chosen on a sample of two.

**Unresolved:** coverage could not be confirmed either way for `imdb.com`,
`myntra.com`, `naukri.com`, `github.com`, `wikipedia.org`, `goodreads.com`
and `stackoverflow.com`. Bright Data's public docs list only a partial
catalog; the full Scraper Library is behind the account login at
`brightdata.com/cp/datasets`. Check there and remove any that are covered.

**Next:** unchanged — still the baseline run, which still needs
credentials.

---

## 2026-08-20 — Phase 1

**Built:** The complete Phase 1 harness, all eight modules per PLAN.md §5 —
`fetcher` (Bright Data Web Unlocker, `format: raw`, 90s timeout), `extract`
(JSON-LD / OG / title, regex only), `classify` (four buckets), `runner`
(sequential, 1.5s sleep, never raises), `report` (table + counts +
headline), plus the CLI, the fixed 20-URL set, README and `.env.example`.
Dependency list is one entry: `requests`.

**Baseline:** **NOT YET MEASURED.** No Bright Data credentials in the build
environment, so the harness has never made a real request. This is the one
Phase 1 acceptance criterion still open, and Phase 2 must not start before
it is filled in. To produce it:

```bash
set -a; source .env; set +a
python -m scraper --save-html html/
```

Then replace this block with:

```
Baseline: JSONLD n, OG_ONLY n, NOTHING n, BLOCKED n, ERROR n → n/20 (n%)
Rich:     n/20 (n%)
```

**Verified without credentials:** extraction and reporting were exercised
against local fixtures covering every bucket and every JSON-LD shape — bare
object, list of objects, `@graph` wrapper, CDATA- and comment-wrapped
payloads, and a malformed block alongside a valid one. The full CLI was run
end to end with `fetch` stubbed: 20 URLs, 7 forced failures, every URL
landing in exactly one bucket, `results.json` written, no crash. `--url`,
`--group`, `--out`, `--save-html`, the mutually-exclusive-flags error and
the missing-token exit were all checked.

**Deviations from PLAN.md** (three, all small, all in service of §9):

1. **`BASELINE` is `JSONLD` alone, not `JSONLD + OG_ONLY`.** The plan counts
   an OG hit as usable. An OG hit is a title, a description and a picture --
   a link preview, not data about the page -- and Group B was picked
   expecting exactly that, so the plan's definition hands roughly a third of
   the set to the "usable" column for something the project is not trying to
   produce. Counting it would have read close to the 80% goal while the real
   figure sat far below. One number, one rule: count the `JSONLD` bucket.
2. **Chrome-only JSON-LD does not count as a hit.** Nearly every homepage
   ships `Organization` + `WebSite` + `BreadcrumbList` and nothing else --
   a non-empty `jsonld` list carrying no page content. `classify` now falls
   such a page through to the checks below it, exactly as if it had shipped
   no JSON-LD at all. This is the one change to the bucket rule itself; the
   report prints how often it fired.
3. **`--save-html DIR` added.** §9 requires a note on *how* each site
   failed. Without the HTML on disk that means hand-refetching every
   failure, which in practice means not doing it. Off by default.

The result record gained one key, `boilerplate_only: bool`. Otherwise it is
the shape PLAN.md specifies.

An earlier revision printed two headline numbers (`RICH` above `BASELINE`)
and marked chrome-only rows with `*`. That was three ideas to hold at once
for one measurement. Collapsed to the single rule above -- same arithmetic,
one fewer concept.

**Surprises:** none yet — nothing has hit the network.

**Known weak spots in the instrument** (record what these do to the real
numbers when the run happens, do not fix them pre-emptively):

- `BLOCKED` is `len(page) < 5000`, which merges two failures §9 wants told
  apart. A Cloudflare interstitial is often 20–50 KB and will land in
  `NOTHING`, reading as "site has no structured data". A genuinely small
  real page lands in `BLOCKED` — watch `news.ycombinator.com/item?id=1`
  specifically, it is a single 2006 comment in minimal markup.
- `classify` checks size first, so a small page carrying good JSON-LD
  buckets as `BLOCKED`. Per PLAN.md's stated order; noted in case it bites.
- `format: raw` returns the body alone — no final URL, no upstream status
  code. The PLAN.md §3 envelope wants `final_url`, and block detection
  would be much better with the real status. Switching to `format: json`
  later means rewriting `fetch` and re-running the baseline for
  comparability. Worth deciding before the number is taken, not after.

**Blocked on:** Bright Data credentials. Nothing else.

**Next:** run the set twice, back to back, and record both lines. PLAN.md §1
calls consistency as important as the number, but nothing in Phase 1 as
specified measures it, and Group C is exactly where flapping is expected.
Two runs cost three minutes and 40 Unlocker requests. Then read the failure
distribution: mostly `BLOCKED`/`ERROR` means Phase 2 is fetching, mostly
`NOTHING` means Phase 2 is extraction heuristics.
