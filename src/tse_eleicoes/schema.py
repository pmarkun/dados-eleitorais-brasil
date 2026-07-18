from __future__ import annotations

import re

import pyarrow as pa
import pyarrow.compute as pc


SCHEMA_VERSION = 2
DATE_FORMATS = (
    "%d/%m/%Y",
    "%Y-%m-%d",
    "%d-%m-%Y",
    "%d/%m/%Y %H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
)


class ConversionError(RuntimeError):
    pass


def type_for_column(name: str) -> pa.DataType:
    upper = name.upper()
    if upper in {"ANO_ELEICAO", "AA_ELEICAO"} or upper.startswith("QT_"):
        return pa.int64()
    if upper.startswith("VR_"):
        return pa.decimal128(20, 2)
    if upper.startswith("DT_"):
        return pa.date32()
    return pa.string()


def schema_for(
    names: list[str], metadata: dict[bytes, bytes] | None = None
) -> pa.Schema:
    return pa.schema(
        [pa.field(name, type_for_column(name)) for name in names], metadata=metadata
    )


def _clean_string(array: pa.Array) -> pa.Array:
    stripped = pc.utf8_trim_whitespace(array)
    return pc.if_else(pc.equal(stripped, ""), pa.scalar(None, pa.string()), stripped)


def _invalid_values(source: pa.Array, converted: pa.Array) -> list[str]:
    invalid = pc.and_(pc.is_valid(source), pc.is_null(converted))
    values = pc.filter(source, invalid).to_pylist()
    return [str(value) for value in values[:5]]


def _convert_date(array: pa.Array, name: str) -> pa.Array:
    converted = None
    for date_format in DATE_FORMATS:
        parsed = pc.strptime(array, format=date_format, unit="s", error_is_null=True)
        converted = parsed if converted is None else pc.coalesce(converted, parsed)
    invalid = _invalid_values(array, converted)
    if invalid:
        raise ConversionError(f"Valores de data inválidos em {name}: {invalid}")
    return pc.cast(converted, pa.date32())


def _convert_decimal(array: pa.Array, name: str) -> pa.Array:
    has_comma = pc.match_substring_regex(array, pattern=",")
    brazilian = pc.replace_substring(array, ".", "")
    brazilian = pc.replace_substring(brazilian, ",", ".")
    normalized = pc.if_else(has_comma, brazilian, array)
    try:
        return pc.cast(normalized, pa.decimal128(20, 2))
    except (pa.ArrowInvalid, pa.ArrowNotImplementedError) as exc:
        values = [value for value in array.to_pylist() if value is not None]
        raise ConversionError(
            f"Valores monetários inválidos em {name}: {values[:5]}"
        ) from exc


def convert_batch(batch: pa.RecordBatch, target_schema: pa.Schema) -> pa.RecordBatch:
    arrays = []
    for field in target_schema:
        source = _clean_string(batch.column(batch.schema.get_field_index(field.name)))
        try:
            if pa.types.is_string(field.type):
                converted = source
            elif pa.types.is_date32(field.type):
                converted = _convert_date(source, field.name)
            elif pa.types.is_decimal(field.type):
                converted = _convert_decimal(source, field.name)
            else:
                converted = pc.cast(source, field.type)
        except (pa.ArrowInvalid, pa.ArrowNotImplementedError) as exc:
            values = [value for value in source.to_pylist() if value is not None]
            raise ConversionError(
                f"Valores inválidos em {field.name}: {values[:5]}"
            ) from exc
        arrays.append(converted)
    return pa.RecordBatch.from_arrays(arrays, schema=target_schema)


def description_for(name: str) -> str:
    upper = name.upper()
    if upper in {"ANO_ELEICAO", "AA_ELEICAO"}:
        return "Ano da eleição."
    if upper == "NR_CANDIDATO":
        return "Número do candidato na urna; preservado como texto."
    if upper == "SQ_CANDIDATO":
        return "Identificador sequencial do candidato no TSE."
    if upper == "SQ_PRESTADOR_CONTAS":
        return "Identificador da prestação de contas no TSE."
    if upper.startswith("QT_"):
        return "Quantidade informada pelo TSE."
    if upper.startswith("VR_"):
        return "Valor monetário em reais, com duas casas decimais."
    if upper.startswith("DT_"):
        return "Data informada pelo TSE."
    if re.match(r"^(CD|NR|SQ)_", upper):
        return "Código ou identificador original do TSE; preservado como texto."
    return "Campo original do TSE; sem descrição específica catalogada."
