# Competitor product scraper

Small Python automation to scrape products (name, price, description) from competitor sites like `takeaware.com` and [`hygieneproducten.be`](https://www.hygieneproducten.be/) and send the data to Google Sheets (or CSV).

## 1. Setup

1. **Create and activate a virtualenv (optional but recommended)**

   ```bash
   cd /Users/m1/test-competitor-site
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   playwright install
   ```

3. **Google Sheets credentials**

   - Create a Google Cloud **service account** with access to Google Sheets.
   - Create a JSON key for it and save it somewhere on disk, e.g. `~/secrets/google-service-account.json`.
   - Share your target Google Sheet with the service account email (Editor access).

4. **Environment variables**

   Create a `.env` file in this folder:

   ```bash
   touch .env
   ```

   Put at least:

   ```dotenv
   GOOGLE_SERVICE_ACCOUNT_JSON=/absolute/path/to/google-service-account.json
   GOOGLE_SHEET_ID=your_google_sheet_id_here
   GOOGLE_SHEET_TAB=CompetitorData
   ```

   You can find the sheet ID in the URL of your Google Sheet: `https://docs.google.com/spreadsheets/d/<SHEET_ID>/edit`.

## 2. Running the scraper

Basic examples:

```bash
# Scrape ALL categories from hygieneproducten.be and push to Google Sheets
python main.py --site hygieneproducten --max-pages 0

# Scrape ALL products from takeaware.com (via /collections/all) and push to Google Sheets
python main.py --site takeaware --max-pages 0

# Scrape hygieneproducten.be (single category URL) and push to Google Sheets instead of all
python main.py --site hygieneproducten --url "https://www.hygieneproducten.be/toiletpapier/" --max-pages 0

# Scrape takeaware.com (collection URL) and push to Google Sheets
python main.py --site takeaware --url "https://www.takeaware.com/collections/hygiene"

# Output to CSV instead of Google Sheets
python main.py --site takeaware --url "https://www.takeaware.com/collections/hygiene" --output csv --csv-path data/takeaware_hygiene.csv
```

Flags:

- `--site`: `hygieneproducten` or `takeaware`
- `--url`: category / collection URL to scrape. If omitted, the scraper will try to discover all relevant categories for the given site and scrape them all.
- `--output`: `google-sheets` (default) or `csv`
- `--csv-path`: path for CSV when `--output csv`
- `--max-pages`: number of listing pages per category to follow; use `0` for "no limit" (all pages)

## 3. Scheduling (simple automation)

To run this automatically every day on macOS, add a cron entry:

```bash
crontab -e
```

Example (run every day at 06:00):

```cron
0 6 * * * cd /Users/m1/test-competitor-site && /usr/bin/env python3 main.py --site takeaware --url "https://www.takeaware.com/collections/hygiene" >> logs/scrape.log 2>&1
```

You can add multiple cron lines for different sites / URLs.

## 4. Notes about selectors

The HTML structure of `takeaware.com` and [`hygieneproducten.be`](https://www.hygieneproducten.be/) can change over time. The scrapers are written with typical e‑commerce markup in mind (product grid items, title links, price spans, etc.). If the sites update their theme, you might only need to tweak the CSS selectors in:

- `scrapers/hygieneproducten.py`
- `scrapers/takeaware.py`

to restore correct scraping.

