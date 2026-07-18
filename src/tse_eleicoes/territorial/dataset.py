from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import geopandas as gpd
import pandas as pd


TERRITORIAL_FAMILIES = frozenset(
    {
        "polling_sites",
        "sector_site_assignments",
        "site_demographic_profiles",
        "site_context_indicators",
        "site_profile_comparison",
        "site_turnout",
        "site_vote_results",
    }
)
GEOSPATIAL_FAMILIES = frozenset({"polling_sites", "sector_site_assignments"})


@dataclass(frozen=True)
class TerritoryPartition:
    """One election/census/UF territorial partition and its reusable products."""

    data_dir: Path
    election_year: int
    census_year: int
    uf: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "data_dir", Path(self.data_dir).expanduser().resolve())
        object.__setattr__(self, "uf", self.uf.upper())

    @property
    def partition(self) -> Path:
        return Path(
            f"election_year={self.election_year}/census_year={self.census_year}/uf={self.uf}"
        )

    @property
    def families(self) -> tuple[str, ...]:
        return tuple(sorted(TERRITORIAL_FAMILIES))

    def path(self, family: str) -> Path:
        if family not in TERRITORIAL_FAMILIES:
            choices = ", ".join(sorted(TERRITORIAL_FAMILIES))
            raise ValueError(
                f"Família territorial desconhecida: {family}. Opções: {choices}"
            )
        return self.data_dir / "parquet" / family / self.partition / "data.parquet"

    def read(self, family: str) -> pd.DataFrame:
        source = self.path(family)
        if not source.exists():
            raise FileNotFoundError(
                f"Produto territorial não encontrado: {source}. "
                "Execute `tse-eleicoes territory-build`."
            )
        if family in GEOSPATIAL_FAMILIES:
            return gpd.read_parquet(source)
        return pd.read_parquet(source)

    @property
    def report_path(self) -> Path:
        return (
            self.data_dir
            / "reports"
            / "territory"
            / self.partition
            / "territory_validation.html"
        )

    def missing(self) -> tuple[str, ...]:
        return tuple(
            family for family in self.families if not self.path(family).exists()
        )
