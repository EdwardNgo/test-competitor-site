import argparse
import os
from typing import List, Dict

from dotenv import load_dotenv

from scrapers import SCRAPERS
from scrapers.base import BaseScraper
from exporters.base import BaseExporter
from exporters.google_sheets import GoogleSheetsExporter
from exporters.csv_exporter import CsvExporter


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scrape competitor products and send them to Google Sheets or CSV."
    )
    parser.add_argument(
        "--site",
        required=True,
        choices=["hygieneproducten", "takeaware"],
        help="Which competitor site to scrape.",
    )
    parser.add_argument(
        "--url",
        required=False,
        help=(
            "Category / collection URL to scrape. "
            "If omitted, the scraper will try to discover all relevant "
            "category URLs for the given site and scrape them all."
        ),
    )
    parser.add_argument(
        "--output",
        choices=["google-sheets", "csv"],
        default="google-sheets",
        help="Where to send the data.",
    )
    parser.add_argument(
        "--csv-path",
        help="CSV path when using --output csv (e.g. data/output.csv).",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=5,
        help="Maximum number of paginated listing pages to follow.",
    )
    return parser.parse_args()


def run_scraper(args: argparse.Namespace) -> List[Dict]:
    scraper: BaseScraper = SCRAPERS.get(args.site)  # type: ignore[assignment]
    if not scraper:
        raise ValueError(f"Unsupported site: {args.site}")
    # If a specific URL is provided, just scrape that.
    if args.url:
        return scraper.scrape(args.url, max_pages=args.max_pages)

    # Otherwise, attempt site-specific discovery of all relevant category URLs.
    start_urls = scraper.discover_start_urls()
    if not start_urls:
        raise SystemExit(
            f"No URL provided and scraper for site '{args.site}' does not "
            "support automatic category discovery. Please pass --url."
        )

    all_products: List[Dict] = []
    for url in start_urls:
        print(f"Scraping {args.site} category: {url}")
        all_products.extend(scraper.scrape(url, max_pages=args.max_pages))

    return all_products


def main() -> None:
    load_dotenv()
    args = parse_args()

    products = run_scraper(args)

    if not products:
        print("No products scraped.")
        return

    print(f"Scraped {len(products)} products from {args.site}.")

    exporter: BaseExporter

    if args.output == "csv":
        if not args.csv_path:
            raise SystemExit("--csv-path is required when --output csv")
        exporter = CsvExporter(args.csv_path)
        exporter.export(products)
        print(f"Wrote CSV to {args.csv_path}")
        return

    # Google Sheets output
    sheet_id = os.getenv("GOOGLE_SHEET_ID")
    credentials_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
    sheet_tab = os.getenv("GOOGLE_SHEET_TAB", f"{args.site}_data")

    if not sheet_id or not credentials_path:
        raise SystemExit(
            "GOOGLE_SHEET_ID and GOOGLE_SERVICE_ACCOUNT_JSON must be set (via env or .env) "
            "when using Google Sheets output."
        )

    exporter = GoogleSheetsExporter(
        spreadsheet_id=sheet_id,
        worksheet_name=sheet_tab,
        credentials_path=credentials_path,
    )
    exporter.export(products)
    print(f"Exported {len(products)} products to Google Sheet tab '{sheet_tab}'.")


if __name__ == "__main__":
    main()

