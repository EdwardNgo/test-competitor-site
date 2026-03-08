from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, List, Optional

import requests
from bs4 import BeautifulSoup


class BaseScraper(ABC):
    """
    Simple interface/base class for scrapers.

    Subclasses should implement `scrape` or inherit from `PaginatedScraper`
    for common pagination behaviour.
    """

    site_name: str

    @abstractmethod
    def scrape(self, start_url: str, max_pages: int = 5) -> List[Dict]:
        raise NotImplementedError

    def discover_start_urls(self) -> List[str]:
        """
        Optionally return a list of category/collection URLs to scrape when
        the caller does not provide a specific `start_url`.

        Default implementation returns an empty list, meaning the scraper
        requires an explicit URL.
        """
        return []


class PaginatedScraper(BaseScraper):
    """
    Base class for scrapers that:
    - Fetch HTML over HTTP
    - Parse product listing pages
    - Follow "next page" pagination links
    """

    def __init__(self, headers: Optional[Dict[str, str]] = None) -> None:
        self.session = requests.Session()
        if headers:
            self.session.headers.update(headers)

    def scrape(self, start_url: str, max_pages: int = 5) -> List[Dict]:
        url = start_url
        all_products: List[Dict] = []
        pages_seen = 0

        # max_pages <= 0 means "no limit"
        while url and (max_pages <= 0 or pages_seen < max_pages):
            print(f"[{self.site_name}] Fetching page: {url}")
            try:
                resp = self.session.get(url, timeout=30)
                resp.raise_for_status()
            except requests.RequestException as exc:
                # Log and stop scraping this particular chain, but keep
                # previously collected products so the caller can continue
                # with other categories.
                print(f"Failed to fetch {url}: {exc}")
                break

            html = resp.text
            page_products = self.parse_listing_page(html, base_url=url)
            if not page_products:
                # Empty page, assume we've reached the end of this listing.
                break

            all_products.extend(page_products)
            print(
                f"[{self.site_name}] Parsed {len(page_products)} products from: {url}"
            )

            soup = BeautifulSoup(html, "html.parser")
            url = self.find_next_page_url(soup, current_url=url)
            pages_seen += 1

        return all_products

    @abstractmethod
    def parse_listing_page(self, html: str, base_url: str) -> List[Dict]:
        raise NotImplementedError

    @abstractmethod
    def find_next_page_url(self, soup: BeautifulSoup, current_url: str) -> Optional[str]:
        raise NotImplementedError

