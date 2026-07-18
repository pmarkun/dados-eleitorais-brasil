import json
import zipfile
from pathlib import Path

import duckdb

from tse_eleicoes import cli
from tse_eleicoes.catalog import load_catalog
from tse_eleicoes.cli import _cleanup_archives
from tse_eleicoes.database import build_database
from tse_eleicoes.documentation import generate_documentation
from tse_eleicoes.manifest import load_manifest, save_manifest
from tse_eleicoes.models import RemoteResource
from tse_eleicoes.transform import transform_resource


def _resource(dataset: str, filename: str, url: str) -> RemoteResource:
    return RemoteResource(
        dataset, 2024, "package", "Package", dataset, url + filename, "CSV"
    )


def _zip(path: Path, members: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in members.items():
            archive.writestr(name, content.encode("latin1"))


def test_complete_pipeline_generates_database_and_docs(tmp_path):
    catalog = load_catalog()
    raw = tmp_path / "raw" / "2024"
    candidates_zip = raw / "consulta_cand_2024.zip"
    votes_zip = raw / "votacao_candidato_munzona_2024.zip"
    accounts_zip = raw / "accounts.zip"
    _zip(
        candidates_zip,
        {
            "consulta_cand_2024_SP.csv": (
                "ANO_ELEICAO;SQ_CANDIDATO;NR_CANDIDATO;NM_CANDIDATO;SG_PARTIDO;DS_CARGO\n"
                "2024;1;00123;MARIA;ABC;VEREADOR\n"
            )
        },
    )
    _zip(
        votes_zip,
        {
            "votacao_candidato_munzona_2024_SP.csv": (
                "ANO_ELEICAO;SQ_CANDIDATO;NR_CANDIDATO;QT_VOTOS_NOMINAIS\n"
                "2024;1;00123;100\n"
            )
        },
    )
    _zip(
        accounts_zip,
        {
            "receitas_candidatos_2024_SP.csv": (
                "AA_ELEICAO;SQ_PRESTADOR_CONTAS;SQ_CANDIDATO;TP_PRESTACAO_CONTAS;"
                "NR_CPF_CNPJ_DOADOR;VR_RECEITA\n"
                "2024;10;1;FINAL;111;100,50\n"
                "2024;10;1;PARCIAL;222;999,00\n"
            ),
            "despesas_contratadas_candidatos_2024_SP.csv": (
                "AA_ELEICAO;SQ_PRESTADOR_CONTAS;SQ_CANDIDATO;SQ_DESPESA;"
                "TP_PRESTACAO_CONTAS;NR_CPF_CNPJ_FORNECEDOR;VR_DESPESA_CONTRATADA\n"
                "2024;10;1;20;Final;333;80,00\n"
            ),
            "despesas_pagas_candidatos_2024_SP.csv": (
                "AA_ELEICAO;SQ_PRESTADOR_CONTAS;SQ_DESPESA;TP_PRESTACAO_CONTAS;VR_PAGTO_DESPESA\n"
                "2024;10;20;Final;60,00\n"
            ),
        },
    )

    resources = {
        "candidates": _resource(
            "candidates", candidates_zip.name, "https://cdn.tse.jus.br/"
        ),
        "votes": _resource("votes", votes_zip.name, "https://cdn.tse.jus.br/"),
        "revenues": _resource("revenues", accounts_zip.name, "https://cdn.tse.jus.br/"),
        "expenses": _resource("expenses", accounts_zip.name, "https://cdn.tse.jus.br/"),
    }
    paths = {
        "candidates": candidates_zip,
        "votes": votes_zip,
        "revenues": accounts_zip,
        "expenses": accounts_zip,
    }
    for name in ("candidates", "votes", "revenues", "expenses"):
        transform_resource(
            catalog[name], resources[name], paths[name], tmp_path, ufs={"SP"}
        )

    markdown, schema_json = generate_documentation(tmp_path)
    database = build_database(tmp_path)

    assert markdown.exists() and schema_json.exists()
    payload = json.loads(schema_json.read_text())
    assert payload["datasets"]["expenses_paid"]["rows"] == 1
    with duckdb.connect(str(database), read_only=True) as connection:
        row = connection.execute(
            "SELECT NR_CANDIDATO, total_votes, total_revenues, "
            "total_expenses_contracted, total_expenses_paid FROM candidate_metrics"
        ).fetchone()
    assert row == ("00123", 100, 100.50, 80.00, 60.00)


def test_cleanup_removes_only_raw_entry_and_records_it(tmp_path):
    raw = tmp_path / "raw" / "2024" / "source.zip"
    raw.parent.mkdir(parents=True)
    raw.write_bytes(b"zip")
    url = "https://cdn.tse.jus.br/source.zip"
    manifest = load_manifest(tmp_path)
    manifest["downloads"][url] = {"retained": True}
    save_manifest(tmp_path, manifest)

    _cleanup_archives(tmp_path, {url: raw})

    assert not raw.exists()
    assert load_manifest(tmp_path)["downloads"][url]["retained"] is False


def test_cleanup_unlinks_symlink_without_deleting_target(tmp_path):
    target = tmp_path / "original.zip"
    target.write_bytes(b"zip")
    raw = tmp_path / "raw" / "2024" / "source.zip"
    raw.parent.mkdir(parents=True)
    raw.symlink_to(target)

    _cleanup_archives(tmp_path, {"https://cdn.tse.jus.br/source.zip": raw})

    assert target.exists()
    assert not raw.exists()


def test_sync_cleans_shared_archive_only_after_all_transforms(tmp_path, monkeypatch):
    raw = tmp_path / "raw" / "2024" / "accounts.zip"
    raw.parent.mkdir(parents=True)
    raw.write_bytes(b"zip")
    calls = []

    def resolve(spec, year, ufs=None):
        return [_resource(spec.name, raw.name, "https://cdn.tse.jus.br/")]

    def download(*args, **kwargs):
        return raw

    def transform(spec, resource, archive, data_dir, **kwargs):
        assert archive.exists()
        calls.append(spec.name)
        return []

    monkeypatch.setattr(cli, "resolve_resources", resolve)
    monkeypatch.setattr(cli, "download_resource", download)
    monkeypatch.setattr(cli, "transform_resource", transform)
    monkeypatch.setattr(cli, "generate_documentation", lambda data_dir: None)
    monkeypatch.setattr(cli, "build_database", lambda data_dir: None)

    result = cli.main(
        [
            "sync",
            "--years",
            "2024",
            "--datasets",
            "revenues,expenses",
            "--data-dir",
            str(tmp_path),
        ]
    )

    assert result == 0
    assert calls == ["revenues", "expenses"]
    assert not raw.exists()


def test_sync_preserves_archive_when_transform_fails(tmp_path, monkeypatch):
    raw = tmp_path / "raw" / "2024" / "accounts.zip"
    raw.parent.mkdir(parents=True)
    raw.write_bytes(b"zip")

    monkeypatch.setattr(
        cli,
        "resolve_resources",
        lambda spec, year, ufs=None: [
            _resource(spec.name, raw.name, "https://cdn.tse.jus.br/")
        ],
    )
    monkeypatch.setattr(cli, "download_resource", lambda *args, **kwargs: raw)

    def transform(spec, *args, **kwargs):
        if spec.name == "expenses":
            raise RuntimeError("falha simulada")
        return []

    monkeypatch.setattr(cli, "transform_resource", transform)

    result = cli.main(
        [
            "sync",
            "--years",
            "2024",
            "--datasets",
            "revenues,expenses",
            "--data-dir",
            str(tmp_path),
        ]
    )

    assert result == 2
    assert raw.exists()
