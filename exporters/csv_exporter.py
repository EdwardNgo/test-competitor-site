import csv
import os
from typing import List, Dict

from .base import BaseExporter


class CsvExporter(BaseExporter):
    """
    CSV implementation of the exporter interface.
    """

    def __init__(self, path: str) -> None:
        self.path = path

    def export(self, products: List[Dict]) -> None:
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)

        fieldnames = ["name", "price", "currency", "description", "url", "site"]

        with open(self.path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for p in products:
                row = {key: p.get(key, "") for key in fieldnames}
                writer.writerow(row)

