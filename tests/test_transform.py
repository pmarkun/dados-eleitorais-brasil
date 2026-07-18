import zipfile

import pyarrow.parquet as pq
import pyarrow as pa
import pytest

from tse_eleicoes.catalog import load_catalog
from tse_eleicoes.models import RemoteResource
from tse_eleicoes.transform import transform_resource
from tse_eleicoes.schema import ConversionError, convert_batch, schema_for


def test_transform_preserves_identifiers_as_strings(tmp_path):
    raw = tmp_path / "raw" / "2024"
    raw.mkdir(parents=True)
    archive = raw / "consulta_cand_2024.zip"
    csv_content = (
        "ANO_ELEICAO;NR_CANDIDATO;NM_CANDIDATO\n2024;00123;MARIA\n2024;18000;JOAO\n"
    )
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("consulta_cand_2024_SP.csv", csv_content.encode("latin1"))

    spec = load_catalog()["candidates"]
    resource = RemoteResource(
        dataset="candidates",
        year=2024,
        package="candidatos-2024",
        package_title="Candidatos - 2024",
        resource_name="Candidatos",
        url="https://cdn.tse.jus.br/consulta_cand_2024.zip",
        format="CSV",
    )
    outputs = transform_resource(spec, resource, archive, tmp_path, ufs={"SP"})
    table = pq.read_table(outputs[0])
    assert table.column("NR_CANDIDATO").to_pylist() == ["00123", "18000"]
    assert table.num_rows == 2


def test_analytical_types_and_brazilian_values():
    batch = pa.record_batch(
        [
            pa.array(["2024", None]),
            pa.array(["10", None]),
            pa.array(["1.234,56", "10.00"]),
            pa.array(["06/10/2024", None]),
            pa.array(["00123", None]),
        ],
        names=["ANO_ELEICAO", "QT_VOTOS", "VR_RECEITA", "DT_ELEICAO", "NR_CANDIDATO"],
    )
    converted = convert_batch(batch, schema_for(batch.schema.names))

    assert converted.schema.field("ANO_ELEICAO").type == pa.int64()
    assert converted.schema.field("VR_RECEITA").type == pa.decimal128(20, 2)
    assert str(converted.column(2)[0].as_py()) == "1234.56"
    assert converted.column(4).to_pylist() == ["00123", None]


def test_date_columns_accept_tse_timestamps_and_keep_the_date():
    batch = pa.record_batch(
        [pa.array(["06/04/2025 18:28:19"])], names=["DT_RECEBIMENTO_BU_HOR_TSE"]
    )

    converted = convert_batch(batch, schema_for(batch.schema.names))

    assert converted.column(0)[0].as_py().isoformat() == "2025-04-06"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("DT_ELEICAO", "31/99/2024"),
        ("VR_RECEITA", "não é dinheiro"),
        ("QT_VOTOS", "dez"),
    ],
)
def test_invalid_typed_values_fail(name, value):
    batch = pa.record_batch([pa.array([value])], names=[name])
    with pytest.raises(ConversionError):
        convert_batch(batch, schema_for([name]))
