import zipfile

import pandas as pd

from tse_eleicoes.models import RemoteResource
from tse_eleicoes.territorial.sources import (
    resolve_ibge_aggregate,
    transform_census_aggregate,
)


def test_ibge_income_resolver_chooses_latest_release(monkeypatch):
    monkeypatch.setattr(
        "tse_eleicoes.territorial.sources._directory_files",
        lambda _url: [
            "Agregados_por_setores_renda_responsavel_BR_20250501_csv.zip",
            "Agregados_por_setores_renda_responsavel_BR_20260508_csv.zip",
        ],
    )
    resource = resolve_ibge_aggregate("census_income", 2022)
    assert resource.resource_name.endswith("20260508_csv.zip")


def test_census_transform_accepts_sector_alias_and_official_null_markers(tmp_path):
    archive = tmp_path / "raw" / "2022" / "income.zip"
    archive.parent.mkdir(parents=True)
    header = ";".join(["setor"] + [f"V0600{i}" for i in range(1, 7)])
    row = ";".join(["355030805000001", "10", "25", ".", "X", "120", "3000"])
    with zipfile.ZipFile(archive, "w") as output:
        output.writestr("income.csv", f"{header}\n{row}\n".encode("latin1"))
    resource = RemoteResource(
        dataset="census_income",
        year=2022,
        package="ibge",
        package_title="IBGE",
        resource_name="income.zip",
        url="https://example.test/income.zip",
        format="ZIP",
    )

    destination = transform_census_aggregate(resource, archive, tmp_path, uf="SP")
    frame = pd.read_parquet(destination)

    assert frame.loc[0, "CD_SETOR"] == "355030805000001"
    assert pd.isna(frame.loc[0, "V06003"])
    assert pd.isna(frame.loc[0, "V06004"])
    assert frame.loc[0, "V06006"] == 3000
