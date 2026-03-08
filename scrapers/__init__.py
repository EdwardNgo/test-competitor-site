"""
Scraper package for different competitor sites.

Exposes:
- `BaseScraper` / `PaginatedScraper` interfaces (in `base.py`)
- Concrete implementations:
    - `HygieneproductenScraper`
    - `TakeawareScraper`

Also provides a simple registry `SCRAPERS` that maps CLI `--site` values
to instantiated scraper objects.
"""

from .base import BaseScraper, PaginatedScraper  # noqa: F401
from .hygieneproducten import HygieneproductenScraper  # noqa: F401
from .takeaware import TakeawareScraper  # noqa: F401

SCRAPERS = {
    "hygieneproducten": HygieneproductenScraper(),
    "takeaware": TakeawareScraper(),
}


