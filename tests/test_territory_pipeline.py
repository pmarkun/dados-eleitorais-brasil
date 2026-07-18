from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

from tse_eleicoes.territorial import build_territory, generate_territory_report
from tse_eleicoes.territorial.pipeline import AGE_CENSUS_COLUMNS


def _write(frame, root: Path, family: str, partition: str):
    path = root / "parquet" / family / partition / "data.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(path, index=False)


def test_synthetic_territory_pipeline_and_report(tmp_path):
    election = "year=2024/uf=SP"
    census = "census_year=2022/uf=SP"
    common = {
        "ANO_ELEICAO": ["2024", "2024"],
        "SG_UF": ["SP", "SP"],
        "CD_MUNICIPIO": ["71072", "71072"],
        "NR_ZONA": ["1", "1"],
        "NR_LOCAL_VOTACAO": ["1015", "1023"],
        "NR_SECAO": ["1", "2"],
    }
    polling = pd.DataFrame(
        {
            **common,
            "NR_TURNO": ["1", "1"],
            "DS_SITU_LOCAL_VOTACAO": ["BLOQUEADO", "ATIVO"],
            "DS_TIPO_LOCAL": ["Convencional", "Convencional"],
            "NR_LATITUDE": ["-23.005", "-23.005"],
            "NR_LONGITUDE": ["-47.005", "-46.995"],
            "NM_MUNICIPIO": ["São Paulo", "São Paulo"],
            "NM_LOCAL_VOTACAO": ["Escola A", "Escola B"],
            "DS_ENDERECO": ["Rua A", "Rua B"],
            "NM_BAIRRO": ["Centro", "Centro"],
            "NR_CEP": ["00000", "00000"],
            "QT_ELEITOR_SECAO": [100, 100],
        }
    )
    polling = polling.rename(columns={"ANO_ELEICAO": "AA_ELEICAO"})
    _write(polling, tmp_path, "polling_places", election)
    codes = pd.DataFrame(
        {
            "SG_UF": ["SP"],
            "CD_MUNICIPIO_TSE": ["71072"],
            "CD_MUNICIPIO_IBGE": ["3550308"],
        }
    )
    _write(codes, tmp_path, "municipality_codes", "year=2024/uf=BRASIL")

    profile_rows = []
    for index, local in enumerate(("1015", "1023"), start=1):
        for sex, age, race, count in (
            ("MASCULINO", "20 anos", "BRANCA", 60),
            ("FEMININO", "21 a 24 anos", "PARDA", 40),
        ):
            profile_rows.append(
                {
                    "ANO_ELEICAO": "2024",
                    "SG_UF": "SP",
                    "CD_MUNICIPIO": "71072",
                    "NR_ZONA": "1",
                    "NR_LOCAL_VOTACAO": local,
                    "NR_SECAO": str(index),
                    "DS_GENERO": sex,
                    "DS_FAIXA_ETARIA": age,
                    "DS_RACA_COR": race,
                    "QT_ELEITORES_PERFIL": count,
                }
            )
    _write(pd.DataFrame(profile_rows), tmp_path, "electorate_profiles", election)

    election_rows = pd.DataFrame(
        {
            **common,
            "NR_TURNO": [1, 1],
            "NM_TIPO_ELEICAO": ["Eleição Ordinária"] * 2,
            "DS_CARGO": ["Prefeito"] * 2,
            "QT_APTOS": [100, 100],
            "QT_COMPARECIMENTO": [80, 70],
            "QT_ABSTENCOES": [20, 30],
            "QT_VOTOS_BRANCOS": [2, 3],
            "QT_VOTOS_NULOS": [3, 4],
        }
    )
    _write(election_rows, tmp_path, "section_turnout", election)
    vote_rows = pd.DataFrame(
        {
            **common,
            "NR_TURNO": [1, 1],
            "NM_TIPO_ELEICAO": ["Eleição Ordinária"] * 2,
            "CD_CARGO": ["11", "11"],
            "DS_CARGO": ["Prefeito", "Prefeito"],
            "NR_VOTAVEL": ["10", "10"],
            "SQ_CANDIDATO": ["1", "1"],
            "NM_VOTAVEL": ["Candidata", "Candidata"],
            "QT_VOTOS": [50, 40],
        }
    )
    _write(vote_rows, tmp_path, "section_votes", election)

    sectors = gpd.GeoDataFrame(
        {
            "CD_SETOR": ["355030805000001", "355030805000002"],
            "CD_MUN": ["3550308", "3550308"],
        },
        geometry=[
            box(-47.01, -23.01, -47.00, -23.00),
            box(-47.00, -23.01, -46.99, -23.00),
        ],
        crs="EPSG:4326",
    )
    _write(sectors, tmp_path, "census_sectors", census)
    basic = pd.DataFrame(
        {
            "CD_SETOR": sectors["CD_SETOR"],
            "CD_MUN": ["3550308", "3550308"],
            "V0001": [100, 100],
        }
    )
    _write(basic, tmp_path, "census_basic", census)
    demo = {"CD_SETOR": sectors["CD_SETOR"], "V01007": [50, 45], "V01008": [50, 55]}
    for column in AGE_CENSUS_COLUMNS.values():
        demo[column] = [10, 10]
    _write(pd.DataFrame(demo), tmp_path, "census_demography", census)
    race = pd.DataFrame(
        {
            "CD_SETOR": sectors["CD_SETOR"],
            "V01317": [60, 50],
            "V01318": [5, 5],
            "V01319": [0, 0],
            "V01320": [35, 45],
            "V01321": [0, 0],
        }
    )
    _write(race, tmp_path, "census_race", census)

    outputs = build_territory(tmp_path, election_year=2024, census_year=2022, uf="SP")
    assert all(path.exists() for path in outputs.values())
    assert len(gpd.read_parquet(outputs["polling_sites"])) == 2
    assert len(gpd.read_parquet(outputs["sector_site_assignments"])) == 2
    report = generate_territory_report(
        tmp_path, election_year=2024, census_year=2022, uf="SP"
    )
    assert report.exists()
    assert "Validação territorial" in report.read_text(encoding="utf-8")
