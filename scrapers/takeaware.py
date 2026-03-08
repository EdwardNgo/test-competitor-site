from __future__ import annotations

import json
import re
from typing import List, Dict, Optional, Any

from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

from .base import PaginatedScraper


HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; CompetitorScraper/1.0; +https://www.takeaware.com/)"
}
BASE_URL = "https://www.takeaware.com"


class TakeawareScraper(PaginatedScraper):
    site_name = "takeaware.com"

    def __init__(self) -> None:
        super().__init__(headers=HEADERS)

    def _collection_json_url(self, collection_url: str, page: int = 1) -> str:
        """Build the Shopify collection products.json URL for a given page."""
        path = urlparse(collection_url).path.rstrip("/")
        if not path.startswith("/"):
            path = "/" + path
        if path.endswith(".json"):
            base = path
        else:
            base = f"{path}/products.json"
        sep = "&" if "?" in base else "?"
        return f"{BASE_URL}{base}{sep}page={page}"

    def _parse_products_json(self, data: Any) -> List[Dict]:
        """Convert Shopify products.json response to our product dict list."""
        products: List[Dict] = []
        for p in data.get("products") or []:
            title = p.get("title") or ""
            handle = p.get("handle") or ""
            if not title and not handle:
                continue
            url = f"{BASE_URL}/products/{handle}" if handle else ""
            variants = p.get("variants") or []
            price = str(variants[0].get("price", "")) if variants else ""
            body = p.get("body_html") or ""
            # Strip HTML tags for description
            if body:
                body = re.sub(r"<[^>]+>", " ", body)
                body = " ".join(body.split())
            products.append({
                "name": title,
                "price": price,
                "currency": "€",
                "description": body[:500] if body else "",
                "url": url,
                "site": self.site_name,
            })
        return products

    def scrape(self, start_url: str, max_pages: int = 0) -> List[Dict]:
        """
        Scrape collection via Shopify products.json API. Each page returns
        a different set of products; no HTML/JS issues.
        """
        print(f"[{self.site_name}] Starting JSON API scrape: {start_url}")

        all_products: List[Dict] = []
        limit_pages = max_pages if max_pages and max_pages > 0 else 0
        page_num = 1

        while True:
            json_url = self._collection_json_url(start_url, page_num)
            print(f"[{self.site_name}] Fetching page {page_num}: {json_url}")
            try:
                resp = self.session.get(json_url, timeout=30)
                resp.raise_for_status()
                data = resp.json()
            except Exception as e:
                print(f"[{self.site_name}] Failed to fetch {json_url}: {e}")
                break

            page_products = self._parse_products_json(data)
            if not page_products:
                print(f"[{self.site_name}] No products on page {page_num}; stopping.")
                break

            all_products.extend(page_products)
            print(f"[{self.site_name}] Page {page_num}: {len(page_products)} products (total {len(all_products)})")

            if limit_pages and page_num >= limit_pages:
                print(f"[{self.site_name}] Reached max_pages ({limit_pages}); stopping.")
                break

            page_num += 1

        print(f"[{self.site_name}] Scrape finished with {len(all_products)} products.")
        return all_products

    def extract_product_urls_from_listing(self, html: str, base_url: str) -> List[str]:
        """Extract only product URLs from a listing page (no full parse)."""
        soup = BeautifulSoup(html, "html.parser")
        urls: List[str] = []
        selectors = [
            "div.product-grid-item",
            "div.product-card",
            "div.grid-product",
            "li.grid__item",
        ]
        product_nodes = []
        for sel in selectors:
            product_nodes = soup.select(sel)
            if product_nodes:
                break
        if not product_nodes:
            product_nodes = soup.select("article, div[data-product-id]")

        for node in product_nodes:
            link = (
                node.select_one(".card__heading a, .product-item__title, .product-title a")
                or node.select_one("a[href*='/products/']")
            )
            if not link or not link.get("href"):
                continue
            url = link["href"]
            if url.startswith("/"):
                url = "https://www.takeaware.com" + url
            urls.append(url)
        return urls

    def parse_product_page(self, html: str, url: str) -> Optional[Dict]:
        """Parse a single product detail page and return product dict."""
        soup = BeautifulSoup(html, "html.parser")
        title_el = soup.select_one(
            "h1.product__title, h1.product-title, .product-single__title"
        ) or soup.select_one("h1")
        price_el = soup.select_one(
            ".price-item--regular, .price__regular .price-item, .price-item, .product__price .price"
        ) or soup.select_one("[data-product-price]")
        desc_el = soup.select_one(
            ".product__description, .product-single__description, .rte, [data-product-description]"
        )

        name = title_el.get_text(strip=True) if title_el else ""
        price = price_el.get_text(strip=True) if price_el else ""
        description = desc_el.get_text(strip=True) if desc_el else ""

        if not name:
            return None

        return {
            "name": name,
            "price": price,
            "currency": "€",
            "description": description,
            "url": url,
            "site": self.site_name,
        }

    def parse_listing_page(self, html: str, base_url: str) -> List[Dict]:
        soup = BeautifulSoup(html, "html.parser")
        products: List[Dict] = []

        # TakeAware is Shopify-like: products typically live in grid items
        selectors = [
            "div.product-grid-item",
            "div.product-card",
            "div.grid-product",
            "li.grid__item",
        ]
        product_nodes = []
        for sel in selectors:
            product_nodes = soup.select(sel)
            if product_nodes:
                break

        # Fallback: use any element that looks like it contains product titles
        if not product_nodes:
            product_nodes = soup.select("article, div[data-product-id]")

        for idx, node in enumerate(product_nodes, start=1):
            title_el = (
                node.select_one(
                    ".card__heading a, .product-item__title, .product-title a"
                )
                or node.select_one("a[href*='/products/']")
            )
            price_el = node.select_one(
                ".price-item--regular, .price__regular .price-item, .price"
            )
            desc_el = node.select_one(
                ".card__content, .product-item__description, .product-description"
            )

            if not title_el:
                continue

            name = title_el.get_text(strip=True)
            url = title_el.get("href") or base_url
            if url.startswith("/"):
                # Make absolute
                url = "https://www.takeaware.com" + url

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

        return products

    def find_next_page_url(
        self, soup: BeautifulSoup, current_url: str
    ) -> Optional[str]:
        # Prefer explicit "next" link if present
        link = soup.find("a", rel="next")
        if link and link.get("href"):
            href = link["href"]
            if href.startswith("/"):
                href = "https://www.takeaware.com" + href
            return href

        link = soup.select_one("a.pagination__item--next, a.btn--pagination-next")
        if link and link.get("href"):
            href = link["href"]
            if href.startswith("/"):
                href = "https://www.takeaware.com" + href
            return href

        # Fallback: increment ?page=N in the current URL.
        parsed = urlparse(current_url)
        qs = parse_qs(parsed.query)
        try:
            current_page = int(qs.get("page", ["1"])[0])
        except ValueError:
            current_page = 1
        qs["page"] = [str(current_page + 1)]
        new_query = urlencode(qs, doseq=True)
        next_url = urlunparse(parsed._replace(query=new_query))
        return next_url

    def discover_start_urls(self) -> List[str]:
        """
        For TakeAware (Shopify-like), `/collections/all` is the standard
        "all products" collection.
        """
        return ["https://www.takeaware.com/collections/all"]

