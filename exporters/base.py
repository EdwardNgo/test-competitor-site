from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, List


class BaseExporter(ABC):
    """
    Simple interface/base class for exporters.

    All concrete exporters must implement `export(products)`.
    """

    @abstractmethod
    def export(self, products: List[Dict]) -> None:
        raise NotImplementedError

