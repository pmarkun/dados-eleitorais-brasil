from __future__ import annotations

import hashlib
import json
import math
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import geopandas as gpd
import pandas as pd

from ..manifest import load_manifest, save_manifest


LOCAL_KEYS = ["ANO_ELEICAO", "SG_UF", "CD_MUNICIPIO", "NR_ZONA", "NR_LOCAL_VOTACAO"]
SECTION_KEYS = [*LOCAL_KEYS, "NR_SECAO"]
AGE_CENSUS_COLUMNS = {
    "15-19": "V01034",
    "20-24": "V01035",
    "25-29": "V01036",
    "30-39": "V01037",
    "40-49": "V01038",
    "50-59": "V01039",
    "60-69": "V01040",
    "70+": "V01041",
}
SEX_CENSUS_COLUMNS = {"Masculino": "V01007", "Feminino": "V01008"}
RACE_CENSUS_COLUMNS = {
    "Branca": "V01317",
    "Preta": "V01318",
    "Amarela": "V01319",
    "Parda": "V01320",
    "Indígena": "V01321",
}

CONTEXT_CENSUS_FILES = (
    "census_literacy",
    "census_households",
    "census_services",
    "census_surroundings",
    "census_income",
)


def _read_parquet(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Parquet necessário não encontrado: {path}")
    return duckdb.sql(f"SELECT * FROM read_parquet('{path.as_posix()}')").df()


def _duckdb_connection(data_dir: Path) -> duckdb.DuckDBPyConnection:
    memory_limit = os.environ.get("TSE_DUCKDB_MEMORY_LIMIT", "2GB").upper()
    if not re.fullmatch(r"[1-9][0-9]*(?:MB|GB)", memory_limit):
        raise ValueError("TSE_DUCKDB_MEMORY_LIMIT deve usar MB ou GB, por exemplo 2GB")
    threads = os.environ.get("TSE_DUCKDB_THREADS", "2")
    if not threads.isdigit() or int(threads) < 1:
        raise ValueError("TSE_DUCKDB_THREADS deve ser um inteiro positivo")
    temp_directory = data_dir / ".tmp" / "duckdb"
    temp_directory.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(
        config={
            "memory_limit": memory_limit,
            "threads": threads,
            "temp_directory": str(temp_directory),
            "preserve_insertion_order": "false",
        }
    )


def _register_local_map(
    connection: duckdb.DuckDBPyConnection, local_map: pd.DataFrame
) -> None:
    mapped = local_map[[*LOCAL_KEYS, "site_id"]].copy()
    for column in LOCAL_KEYS:
        mapped[column] = mapped[column].map(_text)
    connection.register("local_map", mapped)


def _local_join_sql(alias: str = "source") -> str:
    return " AND ".join(
        f'CAST({alias}."{column}" AS VARCHAR) = local_map."{column}"'
        for column in LOCAL_KEYS
    )


def _source_path(
    data_dir: Path, family: str, year_key: str, year: int, uf: str
) -> Path:
    return (
        data_dir
        / "parquet"
        / family
        / f"{year_key}={year}"
        / f"uf={uf}"
        / "data.parquet"
    )


def _text(value: object) -> str:
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def _normalized(value: object) -> str:
    text = unicodedata.normalize("NFKD", _text(value))
    return "".join(char for char in text if not unicodedata.combining(char)).upper()


def _mode(values: pd.Series) -> object:
    values = values.dropna()
    if values.empty:
        return None
    modes = values.mode(dropna=True)
    return modes.sort_values().iloc[0] if not modes.empty else values.iloc[0]


def _stable_id(*parts: object) -> str:
    payload = "|".join(_text(part) for part in parts).encode("utf-8")
    return hashlib.sha1(payload).hexdigest()[:20]


def _tse_age_group(label: object) -> str | None:
    normalized = _normalized(label)
    numbers = [int(item) for item in re.findall(r"\d+", normalized)]
    if not numbers:
        return None
    low = numbers[0]
    high = numbers[-1] if len(numbers) > 1 else low
    if high < 16:
        return None
    if low <= 19:
        return "15-19"
    if low <= 24:
        return "20-24"
    if low <= 29:
        return "25-29"
    if low <= 39:
        return "30-39"
    if low <= 49:
        return "40-49"
    if low <= 59:
        return "50-59"
    if low <= 69:
        return "60-69"
    return "70+"


def _tse_sex(label: object) -> str | None:
    normalized = _normalized(label)
    return {"MASCULINO": "Masculino", "FEMININO": "Feminino"}.get(normalized)


def _tse_race(label: object) -> str | None:
    normalized = _normalized(label)
    return {
        "BRANCA": "Branca",
        "PRETA": "Preta",
        "AMARELA": "Amarela",
        "PARDA": "Parda",
        "INDIGENA": "Indígena",
    }.get(normalized)


def _tse_education_group(label: object) -> str | None:
    normalized = _normalized(label)
    if not normalized or "NAO INFORMADO" in normalized:
        return None
    if normalized in {"ANALFABETO", "LE E ESCREVE", "FUNDAMENTAL INCOMPLETO"}:
        return "Até fundamental incompleto"
    if normalized in {"FUNDAMENTAL COMPLETO", "MEDIO INCOMPLETO"}:
        return "Fundamental completo a médio incompleto"
    if normalized in {"ENSINO MEDIO COMPLETO", "MEDIO COMPLETO", "SUPERIOR INCOMPLETO"}:
        return "Médio completo a superior incompleto"
    if normalized == "SUPERIOR COMPLETO":
        return "Superior completo"
    return None


def _prepare_sites(
    polling: pd.DataFrame,
    participating_locals: pd.DataFrame,
    municipality_codes: pd.DataFrame,
    sectors: gpd.GeoDataFrame,
    *,
    election_year: int,
    uf: str,
) -> tuple[gpd.GeoDataFrame, pd.DataFrame, pd.DataFrame]:
    polling = polling.copy()
    if "ANO_ELEICAO" not in polling and "AA_ELEICAO" in polling:
        polling = polling.rename(columns={"AA_ELEICAO": "ANO_ELEICAO"})
    required_columns = {
        *LOCAL_KEYS,
        "NR_SECAO",
        "NR_TURNO",
        "DS_SITU_LOCAL_VOTACAO",
        "DS_TIPO_LOCAL",
        "NR_LATITUDE",
        "NR_LONGITUDE",
        "QT_ELEITOR_SECAO",
    }
    missing_columns = sorted(required_columns - set(polling.columns))
    if missing_columns:
        raise RuntimeError(f"Colunas ausentes em polling_places: {missing_columns}")
    for column in LOCAL_KEYS + ["NR_SECAO"]:
        polling[column] = polling[column].map(_text)
    polling = polling[
        (polling["ANO_ELEICAO"] == str(election_year))
        & (polling["SG_UF"] == uf)
        & (polling["NR_TURNO"].astype(str) == "1")
        & (polling["DS_TIPO_LOCAL"].map(_normalized) == "CONVENCIONAL")
    ].copy()
    participating = participating_locals.copy()
    for column in LOCAL_KEYS:
        participating[column] = participating[column].map(_text)
    polling = polling.merge(
        participating[LOCAL_KEYS].drop_duplicates(),
        on=LOCAL_KEYS,
        how="inner",
        validate="many_to_one",
    )
    polling["latitude"] = pd.to_numeric(polling["NR_LATITUDE"], errors="coerce")
    polling["longitude"] = pd.to_numeric(polling["NR_LONGITUDE"], errors="coerce")
    # TSE commonly uses (-1, -1) as a missing-coordinate sentinel. Restricting
    # coordinates to Brazil also catches that value without geocoding guesses.
    polling.loc[
        ~polling["latitude"].between(-34, 6) | ~polling["longitude"].between(-74, -32),
        ["latitude", "longitude"],
    ] = None

    local_rows = []
    audit_rows = []
    for key, group in polling.groupby(LOCAL_KEYS, dropna=False, sort=True):
        coords = group[["latitude", "longitude"]].dropna().drop_duplicates()
        latitude = _mode(group["latitude"])
        longitude = _mode(group["longitude"])
        record = dict(zip(LOCAL_KEYS, key))
        record.update(
            {
                "latitude": latitude,
                "longitude": longitude,
                "coordinate_variants": len(coords),
                "NM_MUNICIPIO": _mode(group["NM_MUNICIPIO"]),
                "NM_LOCAL_VOTACAO": _mode(group["NM_LOCAL_VOTACAO"]),
                "DS_ENDERECO": _mode(group["DS_ENDERECO"]),
                "NM_BAIRRO": _mode(group["NM_BAIRRO"]),
                "NR_CEP": _mode(group["NR_CEP"]),
                "DS_SITU_LOCAL_VOTACAO": _mode(group["DS_SITU_LOCAL_VOTACAO"]),
                "section_count": group["NR_SECAO"].nunique(),
                "registered_sections": int(
                    pd.to_numeric(group["QT_ELEITOR_SECAO"], errors="coerce")
                    .fillna(0)
                    .sum()
                ),
            }
        )
        local_rows.append(record)
        if len(coords) > 1:
            audit_rows.append({**record, "reason": "coordinate_conflict"})
    locals_frame = pd.DataFrame(local_rows)

    codes = municipality_codes.copy()
    codes["CD_MUNICIPIO_TSE"] = codes["CD_MUNICIPIO_TSE"].map(_text)
    codes["CD_MUNICIPIO_IBGE"] = codes["CD_MUNICIPIO_IBGE"].map(_text)
    codes = codes[codes["SG_UF"] == uf]
    if codes["CD_MUNICIPIO_TSE"].duplicated().any():
        raise RuntimeError("Correspondência municipal TSE-IBGE ambígua")
    locals_frame = locals_frame.merge(
        codes[["CD_MUNICIPIO_TSE", "CD_MUNICIPIO_IBGE"]],
        left_on="CD_MUNICIPIO",
        right_on="CD_MUNICIPIO_TSE",
        how="left",
        validate="many_to_one",
    )
    missing_codes = locals_frame["CD_MUNICIPIO_IBGE"].isna()
    if missing_codes.any():
        names = sorted(
            locals_frame.loc[missing_codes, "NM_MUNICIPIO"].astype(str).unique()
        )
        raise RuntimeError(f"Municípios sem correspondência TSE-IBGE: {names[:10]}")

    valid_coord = locals_frame["latitude"].notna() & locals_frame["longitude"].notna()
    for _, row in locals_frame.loc[~valid_coord].iterrows():
        audit_rows.append({**row.to_dict(), "reason": "missing_or_invalid_coordinate"})
    valid = locals_frame.loc[valid_coord].copy()
    local_geo = gpd.GeoDataFrame(
        valid,
        geometry=gpd.points_from_xy(valid["longitude"], valid["latitude"]),
        crs="EPSG:4326",
    )
    sector_4326 = sectors.to_crs("EPSG:4326")
    sector_4326["CD_MUN"] = sector_4326["CD_MUN"].map(_text)
    municipality_shapes = sector_4326.groupby("CD_MUN").geometry.apply(
        lambda series: series.union_all()
    )
    inside = []
    for _, row in local_geo.iterrows():
        shape = municipality_shapes.get(row["CD_MUNICIPIO_IBGE"])
        inside.append(shape is not None and shape.covers(row.geometry))
    local_geo["inside_municipality"] = inside
    for _, row in local_geo.loc[~local_geo["inside_municipality"]].iterrows():
        payload = row.drop(labels="geometry").to_dict()
        audit_rows.append({**payload, "reason": "outside_municipality"})
    local_geo = local_geo[local_geo["inside_municipality"]].copy()

    local_geo["lat_key"] = local_geo["latitude"].round(7)
    local_geo["lon_key"] = local_geo["longitude"].round(7)
    local_geo["site_id"] = local_geo.apply(
        lambda row: _stable_id(
            election_year, uf, row["CD_MUNICIPIO_IBGE"], row["lat_key"], row["lon_key"]
        ),
        axis=1,
    )
    local_geo["local_id"] = local_geo.apply(
        lambda row: _stable_id(*[row[key] for key in LOCAL_KEYS]), axis=1
    )
    local_map = local_geo[
        [*LOCAL_KEYS, "local_id", "site_id", "CD_MUNICIPIO_IBGE"]
    ].copy()

    sites = []
    for site_id, group in local_geo.groupby("site_id", sort=True):
        first = group.iloc[0]
        sites.append(
            {
                "site_id": site_id,
                "election_year": election_year,
                "uf": uf,
                "CD_MUNICIPIO_IBGE": first["CD_MUNICIPIO_IBGE"],
                "NM_MUNICIPIO": first["NM_MUNICIPIO"],
                "NM_LOCAL_VOTACAO": first["NM_LOCAL_VOTACAO"],
                "DS_ENDERECO": first["DS_ENDERECO"],
                "NM_BAIRRO": first["NM_BAIRRO"],
                "latitude": first["latitude"],
                "longitude": first["longitude"],
                "local_count": len(group),
                "section_count": int(group["section_count"].sum()),
                "registered_sections": int(group["registered_sections"].sum()),
                "component_local_ids": json.dumps(sorted(group["local_id"].tolist())),
                "coordinate_collision": len(group) > 1,
                "geometry": first.geometry,
            }
        )
    sites_geo = gpd.GeoDataFrame(sites, geometry="geometry", crs="EPSG:4326")
    return sites_geo, local_map, pd.DataFrame(audit_rows)


def _assign_sectors(
    sectors: gpd.GeoDataFrame,
    sites: gpd.GeoDataFrame,
) -> tuple[gpd.GeoDataFrame, list[dict]]:
    sectors = sectors.copy()
    sectors["CD_SETOR"] = sectors["CD_SETOR"].map(_text)
    sectors["CD_MUN"] = sectors["CD_MUN"].map(_text)
    assignments = []
    audit = []
    for municipality, municipality_sectors in sectors.groupby("CD_MUN", sort=True):
        municipality_sites = sites[sites["CD_MUNICIPIO_IBGE"] == municipality]
        if municipality_sites.empty:
            audit.append(
                {
                    "reason": "municipality_without_valid_site",
                    "CD_MUNICIPIO_IBGE": municipality,
                    "sector_count": len(municipality_sectors),
                }
            )
            continue
        lon = float(municipality_sites.geometry.x.mean())
        zone = max(18, min(25, int(math.floor((lon + 180) / 6) + 1)))
        metric_crs = f"EPSG:{31960 + zone}"
        polygons_metric = municipality_sectors.to_crs(metric_crs)
        points = polygons_metric.copy()
        points.geometry = points.geometry.representative_point()
        sites_metric = municipality_sites[["site_id", "geometry"]].to_crs(metric_crs)
        nearest = gpd.sjoin_nearest(
            points[["CD_SETOR", "geometry"]],
            sites_metric,
            how="left",
            distance_col="distance_m",
        )
        nearest = nearest.sort_values(
            ["CD_SETOR", "distance_m", "site_id"]
        ).drop_duplicates("CD_SETOR")
        mapped = municipality_sectors.merge(
            nearest[["CD_SETOR", "site_id", "distance_m"]],
            on="CD_SETOR",
            how="left",
            validate="one_to_one",
        )
        assignments.append(mapped)
    if not assignments:
        raise RuntimeError("Nenhum setor pôde ser associado a um local de votação")
    result = gpd.GeoDataFrame(
        pd.concat(assignments, ignore_index=True), geometry="geometry", crs=sectors.crs
    )
    if result["CD_SETOR"].duplicated().any():
        raise RuntimeError("Setor censitário atribuído mais de uma vez")
    return result, audit


def _dissolve_duplicate_sectors(
    sectors: gpd.GeoDataFrame,
) -> tuple[gpd.GeoDataFrame, int]:
    duplicate_features = int(sectors.duplicated("CD_SETOR", keep=False).sum())
    if not duplicate_features:
        return sectors, 0
    municipality_counts = sectors.groupby("CD_SETOR")["CD_MUN"].nunique(dropna=False)
    conflicts = municipality_counts[municipality_counts > 1]
    if not conflicts.empty:
        raise RuntimeError(
            "Setores duplicados associados a municípios diferentes: "
            f"{conflicts.index.astype(str).tolist()[:10]}"
        )
    original_rows = len(sectors)
    dissolved = sectors.dissolve(
        by="CD_SETOR", as_index=False, aggfunc="first", sort=True
    )
    return dissolved, original_rows - len(dissolved)


def _census_profiles(assignments: pd.DataFrame) -> pd.DataFrame:
    rows = []
    dimensions = {
        "age": AGE_CENSUS_COLUMNS,
        "sex": SEX_CENSUS_COLUMNS,
        "race": RACE_CENSUS_COLUMNS,
    }
    for dimension, mapping in dimensions.items():
        for category, column in mapping.items():
            grouped = assignments.groupby("site_id")[column].sum(min_count=1)
            for site_id, count in grouped.items():
                rows.append(
                    {
                        "site_id": site_id,
                        "source": "census",
                        "dimension": dimension,
                        "category": category,
                        "count": count,
                    }
                )
    return pd.DataFrame(rows)


def _tse_profiles(
    profile: pd.DataFrame, local_map: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    frame = profile.copy()
    for column in LOCAL_KEYS:
        frame[column] = frame[column].map(_text)
    frame = frame.merge(
        local_map[[*LOCAL_KEYS, "site_id"]],
        on=LOCAL_KEYS,
        how="inner",
        validate="many_to_one",
    )
    frame["count"] = pd.to_numeric(
        frame["QT_ELEITORES_PERFIL"], errors="coerce"
    ).fillna(0)
    total = (
        frame.groupby("site_id", as_index=False)["count"]
        .sum()
        .rename(columns={"count": "registered_profile"})
    )
    rows = []
    mappings = {
        "age": ("DS_FAIXA_ETARIA", _tse_age_group),
        "sex": ("DS_GENERO", _tse_sex),
        "race": ("DS_RACA_COR", _tse_race),
    }
    for dimension, (column, mapper) in mappings.items():
        categorized = frame.assign(category=frame[column].map(mapper))
        categorized["category"] = categorized["category"].fillna("Não informado")
        grouped = categorized.groupby(["site_id", "category"], as_index=False)[
            "count"
        ].sum()
        grouped["source"] = "tse"
        grouped["dimension"] = dimension
        rows.append(grouped[["site_id", "source", "dimension", "category", "count"]])
    return pd.concat(rows, ignore_index=True), total


def _tse_profiles_from_parquet(
    path: Path, local_map: pd.DataFrame, data_dir: Path
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not path.exists():
        raise FileNotFoundError(f"Parquet necessário não encontrado: {path}")
    connection = _duckdb_connection(data_dir)
    try:
        _register_local_map(connection, local_map)
        join = _local_join_sql()
        registered = connection.execute(
            f"""
            SELECT local_map.site_id,
                   SUM(COALESCE(TRY_CAST(source.QT_ELEITORES_PERFIL AS DOUBLE), 0))
                       AS registered_profile
            FROM read_parquet(?) AS source
            INNER JOIN local_map ON {join}
            GROUP BY local_map.site_id
            """,
            [str(path)],
        ).df()
        rows = []
        mappings = {
            "age": ("DS_FAIXA_ETARIA", _tse_age_group),
            "sex": ("DS_GENERO", _tse_sex),
            "race": ("DS_RACA_COR", _tse_race),
        }
        for dimension, (column, mapper) in mappings.items():
            marginal = connection.execute(
                f"""
                SELECT local_map.site_id, source."{column}" AS raw_category,
                       SUM(COALESCE(TRY_CAST(source.QT_ELEITORES_PERFIL AS DOUBLE), 0))
                           AS count
                FROM read_parquet(?) AS source
                INNER JOIN local_map ON {join}
                GROUP BY local_map.site_id, source."{column}"
                """,
                [str(path)],
            ).df()
            marginal["category"] = marginal["raw_category"].map(mapper)
            marginal["category"] = marginal["category"].fillna("Não informado")
            marginal = marginal.groupby(["site_id", "category"], as_index=False)[
                "count"
            ].sum()
            marginal["source"] = "tse"
            marginal["dimension"] = dimension
            rows.append(
                marginal[["site_id", "source", "dimension", "category", "count"]]
            )
        return pd.concat(rows, ignore_index=True), registered
    finally:
        connection.close()


def _add_proportions(profiles: pd.DataFrame) -> pd.DataFrame:
    result = profiles.copy()
    result["count"] = pd.to_numeric(result["count"], errors="coerce")
    result["known"] = result["category"] != "Não informado"
    denominators = (
        result[result["known"]]
        .groupby(["site_id", "source", "dimension"])["count"]
        .sum(min_count=1)
        .rename("known_denominator")
    )
    result = result.join(denominators, on=["site_id", "source", "dimension"])
    result["proportion"] = result["count"] / result["known_denominator"]
    return result


def _compare_profiles(profiles: pd.DataFrame) -> pd.DataFrame:
    known = profiles[profiles["known"]].copy()
    pivot = known.pivot_table(
        index=["site_id", "dimension", "category"],
        columns="source",
        values="proportion",
        aggfunc="first",
    ).reset_index()
    if "census" not in pivot or "tse" not in pivot:
        return pd.DataFrame(
            columns=["site_id", "dimension", "total_variation_distance", "max_delta_pp"]
        )
    pivot = pivot.dropna(subset=["census", "tse"])
    pivot["delta"] = pivot["tse"] - pivot["census"]
    return pivot.groupby(["site_id", "dimension"], as_index=False).agg(
        total_variation_distance=("delta", lambda values: 0.5 * values.abs().sum()),
        max_delta_pp=("delta", lambda values: 100 * values.abs().max()),
        compared_categories=("category", "count"),
    )


def _context_row(
    site_id: str,
    source: str,
    dimension: str,
    indicator: str,
    label: str,
    numerator: float | None,
    denominator: float | None,
    coverage: float,
    suppressed_sector_count: int = 0,
    value: float | None = None,
) -> dict:
    if value is None:
        missing_numerator = numerator is None or pd.isna(numerator)
        missing_denominator = denominator is None or pd.isna(denominator)
        if missing_numerator or missing_denominator or denominator == 0:
            value = math.nan
        else:
            value = numerator / denominator
    return {
        "site_id": site_id,
        "source": source,
        "dimension": dimension,
        "indicator": indicator,
        "label": label,
        "numerator": numerator,
        "denominator": denominator,
        "value": value,
        "coverage": coverage,
        "suppressed_sector_count": suppressed_sector_count,
    }


def _census_context_indicators(assignments: pd.DataFrame) -> pd.DataFrame:
    site_counts = assignments.groupby("site_id").size().rename("sector_count")
    output: list[pd.DataFrame] = []

    def add_ratio(
        source: str,
        dimension: str,
        indicator: str,
        label: str,
        numerator_columns: tuple[str, ...],
        denominator_columns: tuple[str, ...],
    ) -> None:
        required = list(dict.fromkeys([*numerator_columns, *denominator_columns]))
        if not set(required).issubset(assignments.columns):
            return
        valid = assignments[["site_id", *required]].dropna(subset=required)
        if valid.empty:
            return
        numeric = valid.copy()
        for column in required:
            numeric[column] = pd.to_numeric(numeric[column], errors="coerce")
        numeric = numeric.dropna(subset=required)
        grouped = numeric.groupby("site_id")
        numerator = sum(
            grouped[column].sum(min_count=1) for column in numerator_columns
        )
        denominator = sum(
            grouped[column].sum(min_count=1) for column in denominator_columns
        )
        observed = grouped.size()
        frame = pd.DataFrame(
            {
                "site_id": numerator.index,
                "source": source,
                "dimension": dimension,
                "indicator": indicator,
                "label": label,
                "numerator": numerator,
                "denominator": denominator,
            }
        ).reset_index(drop=True)
        frame["value"] = frame["numerator"] / frame["denominator"]
        frame["coverage"] = frame["site_id"].map(observed) / frame["site_id"].map(
            site_counts
        )
        frame["suppressed_sector_count"] = frame["site_id"].map(site_counts) - frame[
            "site_id"
        ].map(observed)
        output.append(frame)

    add_ratio(
        "census",
        "population",
        "population_density",
        "Densidade populacional (hab./km²)",
        ("V0001",),
        ("AREA_KM2",),
    )
    add_ratio(
        "census",
        "household",
        "average_household_size",
        "Média de moradores por domicílio",
        ("V00005",),
        ("V00001",),
    )
    specs = (
        (
            "literacy",
            "literate_15_plus",
            "Alfabetização (15+)",
            ("V00900",),
            ("V00900", "V00901"),
        ),
        (
            "household",
            "single_person_households",
            "Domicílios com uma pessoa",
            ("V00017",),
            ("V00001",),
        ),
        (
            "housing",
            "apartments",
            "Domicílios em apartamentos",
            ("V00049",),
            ("V00001",),
        ),
        (
            "services",
            "water_network",
            "Abastecimento pela rede geral",
            ("V00111",),
            ("V00001",),
        ),
        (
            "services",
            "sewer_network",
            "Esgotamento por rede geral ou pluvial",
            ("V00309",),
            ("V00001",),
        ),
        (
            "services",
            "waste_collection",
            "Lixo coletado no domicílio",
            ("V00397",),
            ("V00001",),
        ),
        ("surroundings", "paved_street", "Via pavimentada", ("V05006",), ("V05000",)),
        (
            "surroundings",
            "storm_drain",
            "Bueiro ou boca de lobo",
            ("V05009",),
            ("V05000",),
        ),
        (
            "surroundings",
            "public_lighting",
            "Iluminação pública",
            ("V05012",),
            ("V05000",),
        ),
        (
            "surroundings",
            "public_transport",
            "Ponto de ônibus ou van",
            ("V05015",),
            ("V05000",),
        ),
        (
            "surroundings",
            "bicycle_infrastructure",
            "Via sinalizada para bicicleta",
            ("V05018",),
            ("V05000",),
        ),
        ("surroundings", "sidewalk", "Calçada ou passeio", ("V05021",), ("V05000",)),
        (
            "surroundings",
            "sidewalk_obstacle",
            "Obstáculo na calçada",
            ("V05024",),
            ("V05000",),
        ),
        (
            "surroundings",
            "wheelchair_ramp",
            "Rampa para cadeirante",
            ("V05027",),
            ("V05000",),
        ),
        (
            "surroundings",
            "trees",
            "Arborização na face",
            ("V05031", "V05032", "V05033"),
            ("V05000",),
        ),
    )
    for dimension, indicator, label, numerators, denominators in specs:
        add_ratio("census", dimension, indicator, label, numerators, denominators)

    for column, indicator, label in (
        (
            "V06004",
            "mean_responsible_income",
            "Rendimento médio do responsável com renda (R$)",
        ),
        (
            "V06006",
            "median_responsible_income",
            "Rendimento mediano do responsável com renda (R$)",
        ),
    ):
        required = ["V06001", column]
        if not set(required).issubset(assignments.columns):
            continue
        valid = assignments[["site_id", *required]].dropna(subset=required).copy()
        for item in required:
            valid[item] = pd.to_numeric(valid[item], errors="coerce")
        valid = valid.dropna(subset=required)
        valid["weighted"] = valid["V06001"] * valid[column]
        grouped = valid.groupby("site_id")
        numerator = grouped["weighted"].sum(min_count=1)
        denominator = grouped["V06001"].sum(min_count=1)
        observed = grouped.size()
        frame = pd.DataFrame(
            {
                "site_id": numerator.index,
                "source": "census",
                "dimension": "income",
                "indicator": indicator,
                "label": label,
                "numerator": numerator,
                "denominator": denominator,
            }
        ).reset_index(drop=True)
        frame["value"] = frame["numerator"] / frame["denominator"]
        frame["coverage"] = frame["site_id"].map(observed) / frame["site_id"].map(
            site_counts
        )
        frame["suppressed_sector_count"] = frame["site_id"].map(site_counts) - frame[
            "site_id"
        ].map(observed)
        output.append(frame)
    if not output:
        return pd.DataFrame(
            columns=[
                "site_id",
                "source",
                "dimension",
                "indicator",
                "label",
                "numerator",
                "denominator",
                "value",
                "coverage",
                "suppressed_sector_count",
            ]
        )
    return pd.concat(output, ignore_index=True)


def _tse_context_indicators_from_parquet(
    path: Path, local_map: pd.DataFrame, data_dir: Path
) -> pd.DataFrame:
    connection = _duckdb_connection(data_dir)
    rows: list[dict] = []
    try:
        _register_local_map(connection, local_map)
        join = _local_join_sql()
        source_columns = set(
            connection.execute(
                "DESCRIBE SELECT * FROM read_parquet(?)", [str(path)]
            ).df()["column_name"]
        )
        biometrics_sql = (
            "SUM(COALESCE(TRY_CAST(source.QT_ELEITORES_BIOMETRIA AS DOUBLE), 0))"
            if "QT_ELEITORES_BIOMETRIA" in source_columns
            else "0"
        )
        disability_sql = (
            "SUM(COALESCE(TRY_CAST(source.QT_ELEITORES_DEFICIENCIA AS DOUBLE), 0))"
            if "QT_ELEITORES_DEFICIENCIA" in source_columns
            else "0"
        )
        totals = connection.execute(
            f"""
            SELECT local_map.site_id,
                   SUM(COALESCE(TRY_CAST(source.QT_ELEITORES_PERFIL AS DOUBLE), 0)) total,
                   {biometrics_sql} biometrics,
                   {disability_sql} disability
            FROM read_parquet(?) source
            INNER JOIN local_map ON {join}
            GROUP BY local_map.site_id
            """,
            [str(path)],
        ).df()
        for item in totals.itertuples(index=False):
            rows.append(
                _context_row(
                    item.site_id,
                    "tse",
                    "registration",
                    "biometrics",
                    "Eleitorado com biometria",
                    item.biometrics,
                    item.total,
                    1.0,
                )
            )
            rows.append(
                _context_row(
                    item.site_id,
                    "tse",
                    "registration",
                    "disability",
                    "Eleitorado com deficiência declarada",
                    item.disability,
                    item.total,
                    1.0,
                )
            )

        marginal_specs = (
            ("education", "DS_GRAU_ESCOLARIDADE", _tse_education_group),
            (
                "marital_status",
                "DS_ESTADO_CIVIL",
                lambda value: (
                    None
                    if "NAO INFORMADO" in _normalized(value)
                    else _text(value).title()
                ),
            ),
            (
                "voting_obligation",
                "TP_OBRIGATORIEDADE_VOTO",
                lambda value: _text(value).title() or None,
            ),
        )
        for dimension, column, mapper in marginal_specs:
            if column not in source_columns:
                continue
            marginal = connection.execute(
                f"""
                SELECT local_map.site_id, source."{column}" raw_category,
                       SUM(COALESCE(TRY_CAST(source.QT_ELEITORES_PERFIL AS DOUBLE), 0)) count
                FROM read_parquet(?) source
                INNER JOIN local_map ON {join}
                GROUP BY local_map.site_id, source."{column}"
                """,
                [str(path)],
            ).df()
            marginal["category"] = marginal["raw_category"].map(mapper)
            known = marginal[marginal["category"].notna()].copy()
            known = known.groupby(["site_id", "category"], as_index=False)[
                "count"
            ].sum()
            denominators = known.groupby("site_id")["count"].sum()
            total_map = totals.set_index("site_id")["total"]
            for item in known.itertuples(index=False):
                denominator = float(denominators[item.site_id])
                total = float(total_map[item.site_id])
                slug = re.sub(
                    r"[^a-z0-9]+", "_", _normalized(item.category).lower()
                ).strip("_")
                rows.append(
                    _context_row(
                        item.site_id,
                        "tse",
                        dimension,
                        f"{dimension}_{slug}",
                        str(item.category),
                        float(item.count),
                        denominator,
                        denominator / total if total else 0,
                    )
                )
    finally:
        connection.close()
    return pd.DataFrame(rows)


def _site_turnout(turnout: pd.DataFrame, local_map: pd.DataFrame) -> pd.DataFrame:
    frame = turnout.copy()
    for column in LOCAL_KEYS:
        frame[column] = frame[column].map(_text)
    frame = frame[
        (frame["NR_TURNO"].astype(str) == "1")
        & (frame["NM_TIPO_ELEICAO"].map(_normalized) == "ELEICAO ORDINARIA")
        & (frame["DS_CARGO"].map(_normalized) == "PREFEITO")
    ].merge(
        local_map[[*LOCAL_KEYS, "site_id"]],
        on=LOCAL_KEYS,
        how="inner",
        validate="many_to_one",
    )
    columns = [
        "QT_APTOS",
        "QT_COMPARECIMENTO",
        "QT_ABSTENCOES",
        "QT_VOTOS_BRANCOS",
        "QT_VOTOS_NULOS",
    ]
    for column in columns:
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0)
    result = frame.groupby("site_id", as_index=False)[columns].sum()
    result["turnout_rate"] = result["QT_COMPARECIMENTO"] / result["QT_APTOS"]
    result["abstention_rate"] = result["QT_ABSTENCOES"] / result["QT_APTOS"]
    return result


def _participating_locals(turnout: pd.DataFrame) -> pd.DataFrame:
    frame = turnout.copy()
    for column in LOCAL_KEYS:
        frame[column] = frame[column].map(_text)
    frame["QT_APTOS"] = pd.to_numeric(frame["QT_APTOS"], errors="coerce").fillna(0)
    frame = frame[
        (frame["NR_TURNO"].astype(str) == "1")
        & (frame["NM_TIPO_ELEICAO"].map(_normalized) == "ELEICAO ORDINARIA")
        & (frame["DS_CARGO"].map(_normalized) == "PREFEITO")
        & (frame["QT_APTOS"] > 0)
    ]
    return frame[LOCAL_KEYS].drop_duplicates().reset_index(drop=True)


def _site_votes(votes: pd.DataFrame, local_map: pd.DataFrame) -> pd.DataFrame:
    frame = votes.copy()
    for column in LOCAL_KEYS:
        frame[column] = frame[column].map(_text)
    frame = frame[
        (frame["NR_TURNO"] == 1)
        & (frame["NM_TIPO_ELEICAO"].map(_normalized) == "ELEICAO ORDINARIA")
    ].merge(
        local_map[[*LOCAL_KEYS, "site_id"]],
        on=LOCAL_KEYS,
        how="inner",
        validate="many_to_one",
    )
    frame["QT_VOTOS"] = pd.to_numeric(frame["QT_VOTOS"], errors="coerce").fillna(0)
    dimensions = [
        "site_id",
        "CD_CARGO",
        "DS_CARGO",
        "NR_VOTAVEL",
        "SQ_CANDIDATO",
        "NM_VOTAVEL",
    ]
    return frame.groupby(dimensions, dropna=False, as_index=False)["QT_VOTOS"].sum()


def _write_site_votes_from_parquet(
    source_path: Path,
    destination: Path,
    local_map: pd.DataFrame,
    data_dir: Path,
) -> int:
    if not source_path.exists():
        raise FileNotFoundError(f"Parquet necessário não encontrado: {source_path}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".parquet.tmp")
    temporary.unlink(missing_ok=True)
    escaped_destination = temporary.as_posix().replace("'", "''")
    connection = _duckdb_connection(data_dir)
    try:
        _register_local_map(connection, local_map)
        join = _local_join_sql()
        connection.execute(
            f"""
            COPY (
                SELECT local_map.site_id,
                       CAST(source.CD_CARGO AS VARCHAR) AS CD_CARGO,
                       CAST(source.DS_CARGO AS VARCHAR) AS DS_CARGO,
                       CAST(source.NR_VOTAVEL AS VARCHAR) AS NR_VOTAVEL,
                       CAST(source.SQ_CANDIDATO AS VARCHAR) AS SQ_CANDIDATO,
                       CAST(source.NM_VOTAVEL AS VARCHAR) AS NM_VOTAVEL,
                       SUM(COALESCE(TRY_CAST(source.QT_VOTOS AS BIGINT), 0)) AS QT_VOTOS
                FROM read_parquet(?) AS source
                INNER JOIN local_map ON {join}
                WHERE TRY_CAST(source.NR_TURNO AS INTEGER) = 1
                  AND UPPER(CAST(source.NM_TIPO_ELEICAO AS VARCHAR)) IN
                      ('ELEIÇÃO ORDINÁRIA', 'ELEICAO ORDINARIA')
                GROUP BY ALL
            ) TO '{escaped_destination}' (FORMAT PARQUET, COMPRESSION ZSTD)
            """,
            [str(source_path)],
        )
        rows = connection.execute(
            "SELECT COUNT(*) FROM read_parquet(?)", [str(temporary)]
        ).fetchone()[0]
    finally:
        connection.close()
    temporary.replace(destination)
    return int(rows)


def _write_frame_atomic(frame: pd.DataFrame, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".parquet.tmp")
    temporary.unlink(missing_ok=True)
    frame.to_parquet(temporary, compression="zstd", index=False)
    temporary.replace(destination)


def build_territory(
    data_dir: Path,
    *,
    election_year: int,
    census_year: int,
    uf: str,
    force: bool = False,
) -> dict[str, Path]:
    output_root = data_dir / "parquet"
    partition = (
        Path(f"election_year={election_year}")
        / f"census_year={census_year}"
        / f"uf={uf}"
    )
    expected = {
        name: output_root / name / partition / "data.parquet"
        for name in (
            "polling_sites",
            "sector_site_assignments",
            "site_demographic_profiles",
            "site_context_indicators",
            "site_profile_comparison",
            "site_turnout",
            "site_vote_results",
        )
    }
    if not force and all(path.exists() for path in expected.values()):
        return expected

    polling = _read_parquet(
        _source_path(data_dir, "polling_places", "year", election_year, uf)
    )
    turnout = _read_parquet(
        _source_path(data_dir, "section_turnout", "year", election_year, uf)
    )
    profile_path = _source_path(
        data_dir, "electorate_profiles", "year", election_year, uf
    )
    votes_path = _source_path(data_dir, "section_votes", "year", election_year, uf)
    municipality_codes = _read_parquet(
        _source_path(data_dir, "municipality_codes", "year", election_year, "BRASIL")
    )
    sectors = gpd.read_parquet(
        _source_path(data_dir, "census_sectors", "census_year", census_year, uf)
    )
    basic = _read_parquet(
        _source_path(data_dir, "census_basic", "census_year", census_year, uf)
    )
    demography = _read_parquet(
        _source_path(data_dir, "census_demography", "census_year", census_year, uf)
    )
    race = _read_parquet(
        _source_path(data_dir, "census_race", "census_year", census_year, uf)
    )
    for frame in (basic, demography, race):
        frame["CD_SETOR"] = frame["CD_SETOR"].map(_text)
    sectors["CD_SETOR"] = sectors["CD_SETOR"].map(_text)
    sectors["CD_MUN"] = sectors["CD_MUN"].map(_text)
    sectors, dissolved_sector_features = _dissolve_duplicate_sectors(sectors)
    census = sectors.merge(
        basic, on="CD_SETOR", how="left", suffixes=("", "_basic"), validate="one_to_one"
    )
    census = census.merge(demography, on="CD_SETOR", how="left", validate="one_to_one")
    census = census.merge(race, on="CD_SETOR", how="left", validate="one_to_one")
    for family in CONTEXT_CENSUS_FILES:
        source = _source_path(data_dir, family, "census_year", census_year, uf)
        if not source.exists():
            continue
        context = _read_parquet(source)
        context = context.drop(columns=["uf", "census_year"], errors="ignore")
        context["CD_SETOR"] = context["CD_SETOR"].map(_text)
        census = census.merge(context, on="CD_SETOR", how="left", validate="one_to_one")
    if "CD_MUN" not in census:
        raise RuntimeError("CD_MUN ausente após junção da malha com os agregados")

    participating_locals = _participating_locals(turnout)
    sites, local_map, site_audit = _prepare_sites(
        polling,
        participating_locals,
        municipality_codes,
        census,
        election_year=election_year,
        uf=uf,
    )
    assignments, assignment_audit = _assign_sectors(census, sites)
    census_profiles = _census_profiles(assignments)
    tse_profiles, registered = _tse_profiles_from_parquet(
        profile_path, local_map, data_dir
    )
    profiles = _add_proportions(
        pd.concat([census_profiles, tse_profiles], ignore_index=True)
    )
    context_indicators = pd.concat(
        [
            _census_context_indicators(assignments),
            _tse_context_indicators_from_parquet(profile_path, local_map, data_dir),
        ],
        ignore_index=True,
    )
    comparison = _compare_profiles(profiles)
    turnout_sites = _site_turnout(turnout, local_map)

    population_15_plus = (
        assignments.groupby("site_id")[list(AGE_CENSUS_COLUMNS.values())]
        .sum(min_count=1)
        .sum(axis=1, min_count=1)
    )
    sites = sites.merge(registered, on="site_id", how="left", validate="one_to_one")
    sites = sites.merge(
        population_15_plus.rename("census_population_15_plus"),
        on="site_id",
        how="left",
        validate="one_to_one",
    )
    sites["registered_to_census_15_plus"] = (
        sites["registered_profile"] / sites["census_population_15_plus"]
    )

    outputs: dict[str, Path] = {}
    frames = {
        "polling_sites": sites,
        "sector_site_assignments": assignments,
        "site_demographic_profiles": profiles,
        "site_context_indicators": context_indicators,
        "site_profile_comparison": comparison,
        "site_turnout": turnout_sites,
    }
    for name, frame in frames.items():
        destination = expected[name]
        _write_frame_atomic(frame, destination)
        outputs[name] = destination
        print(f"territory {destination} ({len(frame):,} linhas)")

    vote_rows = _write_site_votes_from_parquet(
        votes_path, expected["site_vote_results"], local_map, data_dir
    )
    outputs["site_vote_results"] = expected["site_vote_results"]
    print(f"territory {expected['site_vote_results']} ({vote_rows:,} linhas)")

    quality_dir = (
        data_dir
        / "quality"
        / "territory"
        / f"election_year={election_year}"
        / f"uf={uf}"
    )
    quality_dir.mkdir(parents=True, exist_ok=True)
    site_audit.to_csv(quality_dir / "excluded_polling_places.csv", index=False)
    (quality_dir / "assignment_audit.json").write_text(
        json.dumps(assignment_audit, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    summary = {
        "election_year": election_year,
        "census_year": census_year,
        "uf": uf,
        "polling_sites": len(sites),
        "assigned_sectors": len(assignments),
        "excluded_or_warned_polling_places": len(site_audit),
        "municipalities_without_valid_site": len(assignment_audit),
        "duplicate_sector_features_dissolved": dissolved_sector_features,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    (quality_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    manifest = load_manifest(data_dir)
    manifest["runs"].append({"type": "territory", **summary})
    save_manifest(data_dir, manifest)
    return outputs
