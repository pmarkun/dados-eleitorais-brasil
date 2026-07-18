import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point, box

from tse_eleicoes.territorial.pipeline import (
    _add_proportions,
    _assign_sectors,
    _compare_profiles,
    _dissolve_duplicate_sectors,
    _tse_age_group,
)


def test_tse_age_groups_match_available_census_bands():
    assert _tse_age_group("16 anos") == "15-19"
    assert _tse_age_group("21 a 24 anos") == "20-24"
    assert _tse_age_group("35 a 39 anos") == "30-39"
    assert _tse_age_group("70 a 74 anos") == "70+"
    assert _tse_age_group("Não informado") is None


def test_profile_comparison_uses_total_variation_distance():
    profiles = pd.DataFrame(
        [
            ("s1", "census", "sex", "Masculino", 60),
            ("s1", "census", "sex", "Feminino", 40),
            ("s1", "tse", "sex", "Masculino", 50),
            ("s1", "tse", "sex", "Feminino", 50),
            ("s1", "tse", "sex", "Não informado", 20),
        ],
        columns=["site_id", "source", "dimension", "category", "count"],
    )
    result = _compare_profiles(_add_proportions(profiles))
    assert result.iloc[0]["total_variation_distance"] == pytest.approx(0.1)
    assert result.iloc[0]["max_delta_pp"] == pytest.approx(10)


def test_sector_assignment_is_unique_and_stays_in_municipality():
    sectors = gpd.GeoDataFrame(
        {
            "CD_SETOR": ["350000000000001", "350000000000002"],
            "CD_MUN": ["3500000", "3500000"],
        },
        geometry=[
            box(-47.01, -23.01, -47.00, -23.00),
            box(-47.00, -23.01, -46.99, -23.00),
        ],
        crs="EPSG:4326",
    )
    sites = gpd.GeoDataFrame(
        {"site_id": ["left", "right"], "CD_MUNICIPIO_IBGE": ["3500000", "3500000"]},
        geometry=[Point(-47.005, -23.005), Point(-46.995, -23.005)],
        crs="EPSG:4326",
    )
    assigned, audit = _assign_sectors(sectors, sites)
    assert not audit
    assert assigned["CD_SETOR"].is_unique
    assert dict(zip(assigned["CD_SETOR"], assigned["site_id"])) == {
        "350000000000001": "left",
        "350000000000002": "right",
    }
    assert (assigned["distance_m"] >= 0).all()


def test_duplicate_sector_geometries_are_dissolved():
    sectors = gpd.GeoDataFrame(
        {
            "CD_SETOR": ["350000000000001", "350000000000001"],
            "CD_MUN": ["3500000", "3500000"],
        },
        geometry=[
            box(-47.01, -23.01, -47.00, -23.00),
            box(-47.00, -23.01, -46.99, -23.00),
        ],
        crs="EPSG:4326",
    )

    dissolved, duplicate_features = _dissolve_duplicate_sectors(sectors)

    assert duplicate_features == 1
    assert len(dissolved) == 1
    assert dissolved.geometry.iloc[0].area == pytest.approx(0.0002)
