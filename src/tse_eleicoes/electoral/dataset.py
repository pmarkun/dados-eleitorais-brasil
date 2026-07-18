from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

from ..documentation import FAMILIES


ELECTORAL_FAMILIES = frozenset(
    {
        "candidates",
        "votes",
        "revenues",
        "expenses_contracted",
        "expenses_paid",
        "polling_places",
        "electorate_profiles",
        "section_votes",
        "section_turnout",
        "municipality_codes",
    }
)


@dataclass(frozen=True)
class ElectoralDataset:
    """Convenient, read-only access to an electoral data directory."""

    data_dir: Path

    def __post_init__(self) -> None:
        object.__setattr__(self, "data_dir", Path(self.data_dir).expanduser().resolve())

    @property
    def families(self) -> tuple[str, ...]:
        return tuple(sorted(ELECTORAL_FAMILIES))

    def root(self, family: str) -> Path:
        if family not in ELECTORAL_FAMILIES:
            choices = ", ".join(sorted(ELECTORAL_FAMILIES))
            raise ValueError(
                f"Família eleitoral desconhecida: {family}. Opções: {choices}"
            )
        return self.data_dir / FAMILIES[family]

    def files(self, family: str, *, year: int, uf: str) -> tuple[Path, ...]:
        root = self.root(family)
        uf = uf.upper()
        matches = tuple(
            path
            for path in sorted(root.rglob("*.parquet"))
            if f"year={year}" in path.parts and f"uf={uf}" in path.parts
        )
        if not matches:
            raise FileNotFoundError(
                f"Nenhum Parquet de {family} para year={year}/uf={uf} em {root}"
            )
        return matches

    def read(self, family: str, *, year: int, uf: str) -> pd.DataFrame:
        files = [str(path) for path in self.files(family, year=year, uf=uf)]
        connection = duckdb.connect()
        try:
            return connection.execute(
                "SELECT * FROM read_parquet(?, hive_partitioning=true, union_by_name=true)",
                [files],
            ).df()
        finally:
            connection.close()

    def connect(self, *, read_only: bool = True) -> duckdb.DuckDBPyConnection:
        database = self.data_dir / "eleicoes.duckdb"
        if not database.exists():
            raise FileNotFoundError(
                f"Banco não encontrado: {database}. Execute `tse-eleicoes database`."
            )
        return duckdb.connect(str(database), read_only=read_only)
