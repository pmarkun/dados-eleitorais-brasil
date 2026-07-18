from __future__ import annotations

import csv
import io
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

from .download import sha256_file
from .manifest import load_manifest, save_manifest
from .models import DatasetSpec, RemoteResource
from .schema import SCHEMA_VERSION, ConversionError, convert_batch, schema_for


def _header(
    archive: zipfile.ZipFile, info: zipfile.ZipInfo, encoding: str
) -> list[str]:
    with archive.open(info) as raw:
        text = io.TextIOWrapper(raw, encoding=encoding, newline="")
        names = next(csv.reader(text, delimiter=";"))
    names[0] = names[0].lstrip("\ufeff")
    if len(names) != len(set(names)):
        raise RuntimeError(f"Cabeçalho possui nomes duplicados em {info.filename}")
    return names


def _write_parquet(
    archive: zipfile.ZipFile,
    info: zipfile.ZipInfo,
    destination: Path,
    *,
    encoding: str = "latin1",
    source_url: str | None = None,
    source_sha256: str | None = None,
) -> tuple[int, pa.Schema]:
    names = _header(archive, info, encoding)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.with_suffix(".parquet.tmp")
    read_options = pacsv.ReadOptions(
        block_size=8 * 1024 * 1024, encoding=encoding, use_threads=True
    )
    parse_options = pacsv.ParseOptions(delimiter=";", quote_char='"', double_quote=True)
    convert_options = pacsv.ConvertOptions(
        column_types={name: pa.string() for name in names},
        strings_can_be_null=True,
        null_values=[""],
    )

    rows = 0
    with archive.open(info) as raw:
        reader = pacsv.open_csv(
            raw,
            read_options=read_options,
            parse_options=parse_options,
            convert_options=convert_options,
        )
        schema_metadata = {
            b"source_member": info.filename.encode(),
            b"source_encoding": encoding.encode(),
            b"pipeline_layer": b"analytics-typed",
            b"schema_version": str(SCHEMA_VERSION).encode(),
        }
        if source_url:
            schema_metadata[b"source_url"] = source_url.encode()
        if source_sha256:
            schema_metadata[b"source_sha256"] = source_sha256.encode()
        schema = schema_for(names, schema_metadata)
        with pq.ParquetWriter(
            temp,
            schema,
            compression="zstd",
            use_dictionary=True,
            write_statistics=True,
        ) as writer:
            for batch in reader:
                converted = convert_batch(batch, schema)
                writer.write_batch(converted)
                rows += converted.num_rows
    metadata = pq.read_metadata(temp)
    if metadata.num_rows != rows:
        temp.unlink(missing_ok=True)
        raise RuntimeError(
            f"Contagem divergente em {destination}: {metadata.num_rows} != {rows}"
        )
    if pq.read_schema(temp).remove_metadata() != schema.remove_metadata():
        temp.unlink(missing_ok=True)
        raise RuntimeError(f"Schema divergente em {destination}")
    temp.replace(destination)
    return rows, schema


def _quality_failure(
    data_dir: Path,
    spec: DatasetSpec,
    resource: RemoteResource,
    output: str,
    uf: str,
    exc: Exception,
) -> None:
    import json

    destination = (
        data_dir
        / "quality"
        / "failures"
        / f"{spec.name}-{output}-{resource.year}-{uf}.json"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(
            {
                "dataset": spec.name,
                "output": output,
                "year": resource.year,
                "uf": uf,
                "status": "failed",
                "error": str(exc),
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def transform_resource(
    spec: DatasetSpec,
    resource: RemoteResource,
    archive_path: Path,
    data_dir: Path,
    *,
    ufs: set[str] | None = None,
    include_brasil: bool = False,
    force: bool = False,
) -> list[Path]:
    if not archive_path.exists():
        raise FileNotFoundError(f"Arquivo raw não encontrado: {archive_path}")

    created: list[Path] = []
    manifest = load_manifest(data_dir)
    archive_record = manifest["downloads"].get(resource.url, {})
    source_sha256 = archive_record.get("sha256") or sha256_file(archive_path)
    with zipfile.ZipFile(archive_path) as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
        for output in spec.outputs:
            pattern = re.compile(
                output.member_pattern.format(year=resource.year), re.IGNORECASE
            )
            matched = 0
            for info in infos:
                filename = Path(info.filename).name
                match = pattern.fullmatch(filename)
                if not match:
                    continue
                uf = (match.groupdict().get("uf") or resource.uf or "BRASIL").upper()
                if uf == "BRASIL" and not include_brasil:
                    continue
                if ufs is not None and uf not in ufs:
                    continue
                matched += 1
                root = data_dir / "parquet" / spec.name
                if output.name != "main":
                    root = root / f"type={output.name}"
                destination = (
                    root / f"year={resource.year}" / f"uf={uf}" / "data.parquet"
                )
                key = str(destination.relative_to(data_dir))
                previous = manifest["transforms"].get(key, {})
                if (
                    destination.exists()
                    and not force
                    and previous.get("schema_version") == SCHEMA_VERSION
                    and previous.get("validation") == "passed"
                ):
                    print(f"presente  {destination}")
                    created.append(destination)
                    continue
                try:
                    rows, schema = _write_parquet(
                        archive,
                        info,
                        destination,
                        source_url=resource.url,
                        source_sha256=source_sha256,
                    )
                except (ConversionError, RuntimeError, pa.ArrowException) as exc:
                    destination.with_suffix(".parquet.tmp").unlink(missing_ok=True)
                    _quality_failure(data_dir, spec, resource, output.name, uf, exc)
                    raise
                manifest["transforms"][key] = {
                    "dataset": spec.name,
                    "output": output.name,
                    "year": resource.year,
                    "uf": uf,
                    "source_archive": str(archive_path.relative_to(data_dir)),
                    "source_member": info.filename,
                    "rows": rows,
                    "bytes": destination.stat().st_size,
                    "sha256": sha256_file(destination),
                    "compression": "zstd",
                    "schema_policy": "analytics-typed-all-source-columns",
                    "schema_version": SCHEMA_VERSION,
                    "schema": {field.name: str(field.type) for field in schema},
                    "source_url": resource.url,
                    "source_sha256": source_sha256,
                    "validation": "passed",
                    "transformed_at": datetime.now(timezone.utc).isoformat(),
                }
                save_manifest(data_dir, manifest)
                print(f"parquet   {destination} ({rows:,} linhas)")
                created.append(destination)
            if matched == 0:
                scope = ",".join(sorted(ufs)) if ufs else "todas as UFs"
                raise RuntimeError(
                    f"Nenhum membro de {output.name} encontrado em {archive_path.name} "
                    f"para {scope}; padrão={pattern.pattern}"
                )
    return created
