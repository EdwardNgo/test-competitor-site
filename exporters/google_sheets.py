from typing import List, Dict

import gspread
from google.oauth2.service_account import Credentials

from .base import BaseExporter


SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


class GoogleSheetsExporter(BaseExporter):
    """
    Google Sheets implementation of the exporter interface.
    """

    def __init__(
        self,
        spreadsheet_id: str,
        worksheet_name: str,
        credentials_path: str,
    ) -> None:
        self.spreadsheet_id = spreadsheet_id
        self.worksheet_name = worksheet_name
        self.credentials_path = credentials_path

    def export(self, products: List[Dict]) -> None:
        """
        Overwrites the target worksheet with the given product data.

        Expected product dict keys:
          - name
          - price
          - description
          - url
          - currency (optional)
          - site  (optional)
        """
        creds = Credentials.from_service_account_file(
            self.credentials_path, scopes=SCOPES
        )
        client = gspread.authorize(creds)

        spreadsheet = client.open_by_key(self.spreadsheet_id)

        try:
            worksheet = spreadsheet.worksheet(self.worksheet_name)
        except gspread.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(
                title=self.worksheet_name, rows=1000, cols=10
            )

        # Prepare header and rows
        headers = ["name", "price", "currency", "description", "url", "site"]
        rows = [headers]

        for p in products:
            rows.append(
                [
                    p.get("name", ""),
                    p.get("price", ""),
                    p.get("currency", "€"),
                    p.get("description", ""),
                    p.get("url", ""),
                    p.get("site", ""),
                ]
            )

        # Clear and update
        worksheet.clear()
        worksheet.update("A1", rows, value_input_option="USER_ENTERED")

