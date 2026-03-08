from __future__ import annotations

from typing import List, Dict, Optional, Set

from bs4 import BeautifulSoup
from urllib.parse import urlparse

from .base import PaginatedScraper


HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; CompetitorScraper/1.0; +https://www.hygieneproducten.be/)"
}


class HygieneproductenScraper(PaginatedScraper):
    site_name = "hygieneproducten.be"

    def __init__(self) -> None:
        super().__init__(headers=HEADERS)

    def parse_listing_page(self, html: str, base_url: str) -> List[Dict]:
        soup = BeautifulSoup(html, "html.parser")
        products: List[Dict] = []

        # Primary: typical Magento / Becom-style product grid items
        for idx, item in enumerate(
            soup.select("li.product-item, div.product-item"), start=1
        ):
            name_el = item.select_one(".product-item-link, .product.name a")
            price_el = item.select_one(".price")
            desc_el = item.select_one(
                ".product-item-description, .product.description, .short-description"
            )

            if not name_el:
                continue

            name = name_el.get_text(strip=True)
            url = name_el.get("href") or base_url
            price = price_el.get_text(strip=True) if price_el else ""
            description = desc_el.get_text(strip=True) if desc_el else ""

            print(
                f"[{self.site_name}] Item {idx}: name='{name}', price='{price}', url='{url}'"
            )

            products.append(
                {
                    "name": name,
                    "price": price,
                    "currency": "€",
                    "description": description,
                    "url": url,
                    "site": self.site_name,
                }
            )

        if products:
            return products

        # Fallback: heuristic based on product-detail-like links.
        # This is useful if the HTML structure doesn't expose product-item classes
        # in the static HTML we're receiving.
        home = "https://www.hygieneproducten.be"
        for idx, a in enumerate(soup.select("a[href]"), start=1):
            href = a.get("href")
            text = a.get_text(strip=True)
            if not href or not text:
                continue

            # Normalize to absolute
            if href.startswith("/"):
                href = home.rstrip("/") + href

            if not href.startswith(home):
                continue

            parsed = urlparse(href)
            path = parsed.path.strip("/")
            if not path:
                continue

            # Heuristic: product detail pages tend to have long, hyphenated slugs
            # and often contain digits (article numbers).
            # Skip very short or non-hyphenated paths (likely category or top-level).
            if path.count("-") < 2 and not any(ch.isdigit() for ch in path):
                continue

            print(
                f"[{self.site_name}] Fallback item {idx}: name='{text}', url='{href}'"
            )

            products.append(
                {
                    "name": text,
                    "price": "",
                    "currency": "€",
                    "description": "",
                    "url": href,
                    "site": self.site_name,
                }
            )

        return products

    def find_next_page_url(
        self, soup: BeautifulSoup, current_url: str
    ) -> Optional[str]:
        # Common Magento-style "next" pagination link
        next_link = soup.select_one("a.action.next, li.pages-item-next a")
        if next_link and next_link.get("href"):
            return next_link["href"]
        return None

    def discover_start_urls(self) -> List[str]:
        """
        Discover likely category URLs from the homepage navigation.

        Heuristic:
        - Start from the homepage
        - Collect internal links that look like category/listing pages
          (no query, no anchors, shallow paths, same domain).
        """
        home = "https://www.hygieneproducten.be/"
        resp = self.session.get(home, timeout=30)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")
        urls: Set[str] = set()

        for a in soup.select("a[href]"):
            href = a["href"]
            if not href:
                continue

            # Skip protocol-relative external links like //www.hygienepapier.fr
            if href.startswith("//"):
                continue

            # Normalize to absolute if it's a root-relative path
            if href.startswith("/"):
                href = home.rstrip("/") + href

            # Only keep links under the hygieneproducten.be domain
            if not href.startswith(home):
                continue

            # Skip obvious non-product pages
            lower = href.lower()
            if any(
                skip in lower
                for skip in (
                    "account",
                    "inloggen",
                    "klantenservice",
                    "over-ons",
                    "contact",
                    "wishlist",
                    "cart",
                    "checkout",
                    "privacy",
                    "algemene-voorwaarden",
                )
            ):
                continue

            # Ignore URLs with query or anchors
            if "?" in href or "#" in href:
                continue

            # Ignore file-like URLs
            if any(ext in lower for ext in (".php", ".html", ".aspx", ".pdf")):
                continue

            # Keep relatively shallow paths (category-ish)
            path = href[len(home) :]
            if not path or path == "/":
                continue
            if path.count("/") > 2:
                continue

            urls.add(href.rstrip("/"))

        return sorted(urls)

