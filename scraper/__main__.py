"""CLI entry point."""

import argparse
import json
import os
import sys

from .report import report
from .runner import run
from .urls import GROUPS, read_url_file, urls_for_group


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m scraper",
        description="Phase 1 baseline: embedded schema (L1) only, measured against a fixed URL set.",
    )
    parser.add_argument("--url", help="scrape a single URL instead of the fixed set")
    parser.add_argument("--group", choices=GROUPS, help="only URLs from one group")
    parser.add_argument(
        "--file",
        metavar="PATH",
        help="scrape URLs from a text file, one per line (# comments allowed)",
    )
    parser.add_argument("--out", default="results.json", help="where to write the records")
    parser.add_argument("--save-html", metavar="DIR", help="also write the fetched HTML per URL")
    args = parser.parse_args(argv)

    chosen = [n for n in ("url", "group", "file") if getattr(args, n)]
    if len(chosen) > 1:
        parser.error("--url, --group and --file are mutually exclusive")

    if not os.environ.get("BRIGHTDATA_TOKEN", "").strip():
        print(
            "BRIGHTDATA_TOKEN is not set.\n"
            "  cp .env.example .env, fill it in, then:  set -a; source .env; set +a",
            file=sys.stderr,
        )
        return 2

    if args.url:
        urls = [args.url]
    elif args.file:
        urls = read_url_file(args.file)
    else:
        urls = urls_for_group(args.group)
    if not urls:
        print("No URLs to scrape.", file=sys.stderr)
        return 2

    results = run(urls, save_html_dir=args.save_html)
    report(results)

    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2, ensure_ascii=False)
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
