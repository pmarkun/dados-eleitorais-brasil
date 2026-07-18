from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point

from tse_eleicoes.electoral import ElectoralDataset
from tse_eleicoes.territorial import TerritoryPartition


def test_electoral_dataset_reads_one_partition(tmp_path: Path):
    destination = (
        tmp_path / "parquet" / "candidates" / "year=2024" / "uf=SP" / "data.parquet"
    )
    destination.parent.mkdir(parents=True)
    pd.DataFrame({"SQ_CANDIDATO": ["1"], "NM_CANDIDATO": ["Pessoa"]}).to_parquet(
        destination, index=False
    )

    dataset = ElectoralDataset(tmp_path)
    frame = dataset.read("candidates", year=2024, uf="sp")

    assert frame.loc[0, "NM_CANDIDATO"] == "Pessoa"
    assert dataset.files("candidates", year=2024, uf="SP") == (destination,)


def test_electoral_dataset_rejects_non_electoral_family(tmp_path: Path):
    with pytest.raises(ValueError, match="Família eleitoral desconhecida"):
        ElectoralDataset(tmp_path).root("polling_sites")


def test_territory_partition_reads_geospatial_and_tabular_products(tmp_path: Path):
    partition = TerritoryPartition(tmp_path, 2024, 2022, "sp")
    sites_path = partition.path("polling_sites")
    sites_path.parent.mkdir(parents=True)
    gpd.GeoDataFrame(
        {"site_id": ["site-1"]}, geometry=[Point(-46.6, -23.5)], crs="EPSG:4326"
    ).to_parquet(sites_path, index=False)
    turnout_path = partition.path("site_turnout")
    turnout_path.parent.mkdir(parents=True)
    pd.DataFrame({"site_id": ["site-1"], "eligible_voters": [100]}).to_parquet(
        turnout_path, index=False
    )

    assert isinstance(partition.read("polling_sites"), gpd.GeoDataFrame)
    assert partition.read("site_turnout").loc[0, "eligible_voters"] == 100
    assert "site_vote_results" in partition.missing()
    assert partition.report_path.name == "territory_validation.html"
