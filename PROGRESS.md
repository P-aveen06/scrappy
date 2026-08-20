# PROGRESS

Handoff surface between work sessions. Assume the next session has no
memory of this one. Newest entry first.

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

1. **Two headline numbers, not one.** PLAN.md defines usable as
   `JSONLD + OG_ONLY`. Group B is seven URLs picked expecting OG only, so
   that definition puts 35% of the set in the "usable" column for what is
   really a link preview. The report prints `BASELINE` exactly as specified
   *and* `RICH` above it. Nothing about bucketing changed.
2. **Boilerplate JSON-LD is flagged.** Homepages ship `Organization` +
   `WebSite` + `BreadcrumbList` and nothing else. That is a non-empty
   `jsonld` list, so it buckets as `JSONLD` and counts as a hit while
   yielding zero page content. Such rows are marked `*` and excluded from
   `RICH`. The bucket itself is unchanged.
3. **`--save-html DIR` added.** §9 requires a note on *how* each site
   failed. Without the HTML on disk that means hand-refetching every
   failure, which in practice means not doing it. Off by default.

The result record gained one key, `boilerplate_only: bool`. Otherwise it is
the shape PLAN.md specifies.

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
