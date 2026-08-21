"""The fixed test set.

This list is the measuring stick. Do not add, remove, or reorder entries
without recording the change in PROGRESS.md -- every baseline number is
only comparable against the same set.

Deep links rot. If one 404s, swap in any live page from the same site and
note the swap. The site is what is being tested, not the exact page.

Sites Bright Data already ships a dedicated Web Scraper API for are
excluded: they would be routed to that endpoint, never to this pipeline,
so measuring them here tells us nothing. Removed on 2026-08-20 for that
reason: amazon.in, youtube.com, reddit.com, flipkart.com, x.com. This
makes the set easier than the open web -- the number it produces is the
baseline for URLs the generic pipeline is actually responsible for, not
for any URL a user might paste.
"""

URLS: list[tuple[str, str]] = [
    # Group A -- structured data expected
    ("A", "https://www.imdb.com/title/tt0111161/"),
    ("A", "https://www.goodreads.com/book/show/3735293-clean-code"),
    ("A", "https://www.allrecipes.com/recipe/16354/easy-meatloaf/"),
    ("A", "https://stackoverflow.com/questions/11227809/why-is-processing-a-sorted-array-faster-than-processing-an-unsorted-array"),
    ("A", "https://www.thehindu.com/"),
    # Group B -- probably OG tags only
    ("B", "https://en.wikipedia.org/wiki/Web_scraping"),
    ("B", "https://github.com/scrapy/scrapy"),
    ("B", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/403"),
    ("B", "https://peps.python.org/pep-0008/"),
    ("B", "https://simonwillison.net/"),
    ("B", "https://news.ycombinator.com/item?id=1"),
    # Group C -- expected to be hard
    ("C", "https://news.ycombinator.com/"),
    ("C", "https://www.tn.gov.in/"),
    ("C", "https://www.naukri.com/python-jobs"),
    ("C", "https://www.myntra.com/tshirts"),
]

GROUPS = ("A", "B", "C")


def urls_for_group(group: str | None = None) -> list[str]:
    """URLs in the fixed order. None means all of them."""
    if group is None:
        return [url for _, url in URLS]
    group = group.upper()
    return [url for g, url in URLS if g == group]


def group_of(url: str) -> str:
    """Which group a URL belongs to, or '?' for one passed via --url."""
    for g, u in URLS:
        if u == url:
            return g
    return "?"


def read_url_file(path: str) -> list[str]:
    """URLs from a text file, one per line.

    Blank lines and lines starting with # are skipped, so a list can be
    annotated. Kept separate from URLS on purpose: the fixed set is the
    measuring stick and stays comparable run to run, while a file is for
    exploring a wider sample.
    """
    urls = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line and not line.startswith("#"):
                urls.append(line)
    return urls
