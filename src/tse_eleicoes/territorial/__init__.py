"""API pública para construção e leitura de dados eleitorais territoriais."""

from .dataset import TERRITORIAL_FAMILIES, TerritoryPartition
from .pipeline import build_territory
from .report import generate_territory_report
from .sources import sync_territory_sources

__all__ = [
    "TerritoryPartition",
    "TERRITORIAL_FAMILIES",
    "build_territory",
    "generate_territory_report",
    "sync_territory_sources",
]
