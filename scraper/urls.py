"""The fixed test set.

This list is the measuring stick. Do not add, remove, or reorder entries
without recording the change in PROGRESS.md -- every baseline number is
only comparable against the same set.

Deep links rot. If one 404s, swap in any live page from the same site and
note the swap. The site is what is being tested, not the exact page.
"""

URLS: list[tuple[str, str]] = [
    # Group A -- structured data expected
    ("A", "https://www.imdb.com/title/tt0111161/"),
    ("A", "https://www.goodreads.com/book/show/3735293-clean-code"),
    ("A", "https://www.allrecipes.com/recipe/16354/easy-meatloaf/"),
    ("A", "https://www.amazon.in/dp/B0CHX1W1XY"),
    ("A", "https://stackoverflow.com/questions/11227809/why-is-processing-a-sorted-array-faster-than-processing-an-unsorted-array"),
    ("A", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
    ("A", "https://www.thehindu.com/"),
    # Group B -- probably OG tags only
    ("B", "https://en.wikipedia.org/wiki/Web_scraping"),
    ("B", "https://github.com/scrapy/scrapy"),
    ("B", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/403"),
    ("B", "https://peps.python.org/pep-0008/"),
    ("B", "https://simonwillison.net/"),
    ("B", "https://news.ycombinator.com/item?id=1"),
    ("B", "https://www.reddit.com/r/webscraping/"),
    # Group C -- expected to be hard
    ("C", "https://news.ycombinator.com/"),
    ("C", "https://www.tn.gov.in/"),
    ("C", "https://www.flipkart.com/"),
    ("C", "https://www.naukri.com/python-jobs"),
    ("C", "https://www.myntra.com/tshirts"),
    ("C", "https://x.com/elonmusk"),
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
