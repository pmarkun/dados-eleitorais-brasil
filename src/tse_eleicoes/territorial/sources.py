from __future__ import annotations

import csv
import io
import re
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

from ..catalog import load_catalog
from ..ckan import USER_AGENT, resolve_resource, resolve_resources
from ..download import download_resource, sha256_file
from ..manifest import load_manifest, save_manifest
from ..models import RemoteResource
from ..schema import SCHEMA_VERSION, convert_batch, schema_for
from ..transform import transform_resource


IBGE_AGGREGATES = (
    "https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/"
    "Agregados_por_Setores_Censitarios/Agregados_por_Setor_csv/"
)
IBGE_SURROUNDINGS = (
    "https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/"
    "Agregados_por_Setores_Censitarios_Caracteristicas_urbanisticas_do_"
    "entorno_dos_domicilios/Agregados_por_Setor_csv/"
)
IBGE_INCOME = (
    "https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/"
    "Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel/"
)
IBGE_MESH = (
    "https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/"
    "malhas_de_setores_censitarios__divisoes_intramunicipais/censo_2022/"
    "setores/gpkg/UF/"
)

UF_IBGE_CODES = {
    "AC": "12",
    "AL": "27",
    "AM": "13",
    "AP": "16",
    "BA": "29",
    "CE": "23",
    "DF": "53",
    "ES": "32",
    "GO": "52",
    "MA": "21",
    "MG": "31",
    "MS": "50",
    "MT": "51",
    "PA": "15",
    "PB": "25",
    "PE": "26",
    "PI": "22",
    "PR": "41",
    "RJ": "33",
    "RN": "24",
    "RO": "11",
    "RR": "14",
    "RS": "43",
    "SC": "42",
    "SE": "28",
    "SP": "35",
    "TO": "17",
}

CENSUS_SOURCES = {
    "census_basic": (
        IBGE_AGGREGATES,
        r"Agregados_por_setores_basico_BR(?:_\d{8})?\.zip",
    ),
    "census_demography": (
        IBGE_AGGREGATES,
        r"Agregados_por_setores_demografia_BR\.zip",
    ),
    "census_race": (
        IBGE_AGGREGATES,
        r"Agregados_por_setores_cor_ou_raca_BR\.zip",
    ),
    "census_literacy": (
        IBGE_AGGREGATES,
        r"Agregados_por_setores_alfabetizacao_BR\.zip",
    ),
    "census_households": (
        IBGE_AGGREGATES,
        r"Agregados_por_setores_caracteristicas_domicilio1_BR\.zip",
    ),
    "census_services": (
        IBGE_AGGREGATES,
        r"Agregados_por_setores_caracteristicas_domicilio2_BR(?:_\d{8})?\.zip",
    ),
    "census_surroundings": (
        IBGE_SURROUNDINGS,
        r"Agregados_por_setores_entorno_domic(?:%c3%ad|í)lios_BR\.zip",
    ),
    "census_income": (
        IBGE_INCOME,
        r"Agregados_por_setores_renda_responsavel_BR_\d{8}_csv\.zip",
    ),
}

CENSUS_COLUMNS = {
    "census_basic": (
        "CD_SETOR",
        "SITUACAO",
        "CD_SIT",
        "CD_TIPO",
        "AREA_KM2",
        "CD_UF",
        "NM_UF",
        "CD_MUN",
        "NM_MUN",
        "V0001",
        "V0002",
        "V0005",
        "V0007",
    ),
    "census_demography": tuple(["CD_SETOR"] + [f"V{i:05d}" for i in range(1006, 1042)]),
    "census_race": ("CD_SETOR", "V01317", "V01318", "V01319", "V01320", "V01321"),
    "census_literacy": ("CD_SETOR", "V00900", "V00901"),
    "census_households": (
        "CD_SETOR",
        "V00001",
        "V00005",
        "V00017",
        "V00049",
    ),
    "census_services": (
        "CD_SETOR",
        "V00111",
        "V00309",
        "V00397",
    ),
    "census_surroundings": (
        "CD_SETOR",
        "V05000",
        "V05006",
        "V05009",
        "V05012",
        "V05015",
        "V05018",
        "V05021",
        "V05024",
        "V05027",
        "V05030",
        "V05031",
        "V05032",
        "V05033",
    ),
    "census_income": tuple(["CD_SETOR"] + [f"V0600{i}" for i in range(1, 7)]),
}

CENSUS_FLOAT_COLUMNS = {
    "V0005",
    "V0007",
    "V06003",
    "V06004",
    "V06005",
    "V06006",
}


def _member(archive: zipfile.ZipFile, pattern: str) -> zipfile.ZipInfo:
    regex = re.compile(pattern, re.IGNORECASE)
    matches = [
        info
        for info in archive.infolist()
        if not info.is_dir() and regex.fullmatch(Path(info.filename).name)
    ]
    if len(matches) != 1:
        raise RuntimeError(
            f"Esperado um membro para {pattern}, encontrados {len(matches)}"
        )
    return matches[0]


def _record_transform(
    data_dir: Path,
    destination: Path,
    *,
    dataset: str,
    year: int,
    uf: str,
    source_url: str,
    source_path: Path,
    rows: int,
) -> None:
    manifest = load_manifest(data_dir)
    key = str(destination.relative_to(data_dir))
    manifest["transforms"][key] = {
        "dataset": dataset,
        "year": year,
        "uf": uf,
        "source_archive": str(source_path.relative_to(data_dir)),
        "source_url": source_url,
        "source_sha256": sha256_file(source_path),
        "rows": rows,
        "bytes": destination.stat().st_size,
        "sha256": sha256_file(destination),
        "compression": "zstd",
        "schema_version": SCHEMA_VERSION,
        "validation": "passed",
        "transformed_at": datetime.now(timezone.utc).isoformat(),
    }
    save_manifest(data_dir, manifest)


def transform_national_tse_by_uf(
    resource: RemoteResource,
    archive_path: Path,
    data_dir: Path,
    *,
    member_pattern: str,
    ufs: set[str],
    force: bool = False,
) -> list[Path]:
    destinations = {
        uf: data_dir
        / "parquet"
        / resource.dataset
        / f"year={resource.year}"
        / f"uf={uf}"
        / "data.parquet"
        for uf in sorted(ufs)
    }
    if not force and all(path.exists() for path in destinations.values()):
        return list(destinations.values())

    with zipfile.ZipFile(archive_path) as archive:
        info = _member(archive, member_pattern.format(year=resource.year))
        with archive.open(info) as raw:
            text = io.TextIOWrapper(raw, encoding="latin1", newline="")
            names = next(csv.reader(text, delimiter=";"))
        names[0] = names[0].lstrip("\ufeff")
        if "SG_UF" not in names:
            raise RuntimeError(f"SG_UF ausente em {info.filename}")
        target_schema = schema_for(
            names,
            {
                b"source_url": resource.url.encode(),
                b"source_member": info.filename.encode(),
                b"pipeline_layer": b"analytics-typed",
            },
        )
        writers: dict[str, pq.ParquetWriter] = {}
        temps: dict[str, Path] = {}
        rows = {uf: 0 for uf in ufs}
        try:
            for uf, destination in destinations.items():
                destination.parent.mkdir(parents=True, exist_ok=True)
                temp = destination.with_suffix(".parquet.tmp")
                temp.unlink(missing_ok=True)
                temps[uf] = temp
                writers[uf] = pq.ParquetWriter(temp, target_schema, compression="zstd")
            with archive.open(info) as raw:
                reader = pacsv.open_csv(
                    raw,
                    read_options=pacsv.ReadOptions(
                        block_size=2 * 1024 * 1024, encoding="latin1"
                    ),
                    parse_options=pacsv.ParseOptions(delimiter=";", quote_char='"'),
                    convert_options=pacsv.ConvertOptions(
                        column_types={name: pa.string() for name in names},
                        strings_can_be_null=True,
                        null_values=[""],
                    ),
                )
                uf_index = names.index("SG_UF")
                for batch in reader:
                    for uf in ufs:
                        mask = pc.equal(batch.column(uf_index), uf)
                        filtered = batch.filter(mask)
                        if not filtered.num_rows:
                            continue
                        converted = convert_batch(filtered, target_schema)
                        writers[uf].write_batch(converted)
                        rows[uf] += converted.num_rows
        finally:
            for writer in writers.values():
                writer.close()
        for uf, destination in destinations.items():
            if rows[uf] == 0:
                temps[uf].unlink(missing_ok=True)
                raise RuntimeError(f"Nenhuma linha de {uf} em {info.filename}")
            temps[uf].replace(destination)
            _record_transform(
                data_dir,
                destination,
                dataset=resource.dataset,
                year=resource.year,
                uf=uf,
                source_url=resource.url,
                source_path=archive_path,
                rows=rows[uf],
            )
            print(f"parquet   {destination} ({rows[uf]:,} linhas)")
    return list(destinations.values())


def _directory_files(url: str) -> list[str]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        html = response.read().decode("latin1")
    return re.findall(r'href="([^"?]+)"', html, flags=re.IGNORECASE)


def resolve_ibge_aggregate(dataset: str, census_year: int) -> RemoteResource:
    if census_year != 2022 or dataset not in CENSUS_SOURCES:
        raise ValueError(f"Fonte IBGE não configurada: {dataset}/{census_year}")
    base_url, pattern = CENSUS_SOURCES[dataset]
    regex = re.compile(pattern, re.IGNORECASE)
    matches = sorted(
        name for name in _directory_files(base_url) if regex.fullmatch(name)
    )
    if not matches:
        raise RuntimeError(f"Arquivo IBGE não encontrado para {dataset}")
    filename = matches[-1]
    return RemoteResource(
        dataset=dataset,
        year=census_year,
        package="ibge-censo-2022",
        package_title="Agregados por Setores Censitários",
        resource_name=filename,
        url=base_url + filename,
        format="ZIP",
    )


def resolve_ibge_mesh(uf: str, census_year: int) -> RemoteResource:
    if census_year != 2022:
        raise ValueError(
            "Somente a malha censitária definitiva de 2022 está configurada"
        )
    filename = f"{uf}_setores_CD2022.gpkg"
    return RemoteResource(
        dataset="census_sectors",
        year=census_year,
        package="ibge-censo-2022",
        package_title="Malha de Setores Censitários",
        resource_name=filename,
        url=IBGE_MESH + f"{uf}/" + filename,
        format="GPKG",
        uf=uf,
    )


def transform_census_aggregate(
    resource: RemoteResource,
    archive_path: Path,
    data_dir: Path,
    *,
    uf: str,
    force: bool = False,
) -> Path:
    destination = (
        data_dir
        / "parquet"
        / resource.dataset
        / f"census_year={resource.year}"
        / f"uf={uf}"
        / "data.parquet"
    )
    if destination.exists() and not force:
        return destination
    selected = CENSUS_COLUMNS[resource.dataset]
    prefix = UF_IBGE_CODES[uf]
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.with_suffix(".parquet.tmp")
    temp.unlink(missing_ok=True)
    rows = 0
    with zipfile.ZipFile(archive_path) as archive:
        info = next(
            info
            for info in archive.infolist()
            if info.filename.lower().endswith(".csv")
        )
        with archive.open(info) as raw:
            text = io.TextIOWrapper(raw, encoding="latin1", newline="")
            source_names = next(csv.reader(text, delimiter=";"))
        canonical = {name.upper(): name for name in source_names}
        source_for = {
            name: canonical.get(name)
            or (canonical.get("SETOR") if name == "CD_SETOR" else None)
            for name in selected
        }
        missing = [
            name for name, source_name in source_for.items() if source_name is None
        ]
        if missing:
            raise RuntimeError(f"Colunas IBGE ausentes em {info.filename}: {missing}")
        source_selected = [source_for[name] for name in selected]
        string_columns = {
            "CD_SETOR",
            "SITUACAO",
            "CD_SIT",
            "CD_TIPO",
            "CD_UF",
            "NM_UF",
            "CD_MUN",
            "NM_MUN",
            "AREA_KM2",
        }
        output_schema = pa.schema(
            [
                pa.field(
                    name,
                    pa.string()
                    if name in string_columns
                    else pa.float64()
                    if name in CENSUS_FLOAT_COLUMNS
                    else pa.int64(),
                )
                for name in selected
            ],
            metadata={
                b"source_url": resource.url.encode(),
                b"suppressed_value": b"X and . -> null",
            },
        )
        writer = pq.ParquetWriter(temp, output_schema, compression="zstd")
        try:
            with archive.open(info) as raw:
                reader = pacsv.open_csv(
                    raw,
                    read_options=pacsv.ReadOptions(
                        block_size=2 * 1024 * 1024, encoding="latin1"
                    ),
                    parse_options=pacsv.ParseOptions(delimiter=";", quote_char='"'),
                    convert_options=pacsv.ConvertOptions(
                        include_columns=source_selected,
                        column_types={name: pa.string() for name in source_selected},
                        strings_can_be_null=True,
                        null_values=["", "X", "."],
                    ),
                )
                sector_index = source_selected.index(source_for["CD_SETOR"])
                for batch in reader:
                    batch = batch.filter(
                        pc.starts_with(batch.column(sector_index), prefix)
                    )
                    if not batch.num_rows:
                        continue
                    arrays = []
                    for field, source_name in zip(output_schema, source_selected):
                        array = batch.column(batch.schema.get_field_index(source_name))
                        if pa.types.is_int64(field.type):
                            array = pc.cast(array, pa.int64(), safe=True)
                        elif pa.types.is_float64(field.type):
                            array = pc.replace_substring(array, ",", ".")
                            array = pc.cast(array, pa.float64(), safe=True)
                        arrays.append(array)
                    writer.write_batch(
                        pa.RecordBatch.from_arrays(arrays, schema=output_schema)
                    )
                    rows += batch.num_rows
        finally:
            writer.close()
    if rows == 0:
        temp.unlink(missing_ok=True)
        raise RuntimeError(f"Nenhum setor de {uf} encontrado em {archive_path.name}")
    temp.replace(destination)
    _record_transform(
        data_dir,
        destination,
        dataset=resource.dataset,
        year=resource.year,
        uf=uf,
        source_url=resource.url,
        source_path=archive_path,
        rows=rows,
    )
    print(f"parquet   {destination} ({rows:,} linhas)")
    return destination


def transform_census_mesh(
    resource: RemoteResource,
    source_path: Path,
    data_dir: Path,
    *,
    force: bool = False,
) -> Path:
    import geopandas as gpd

    uf = resource.uf or "BRASIL"
    destination = (
        data_dir
        / "parquet"
        / "census_sectors"
        / f"census_year={resource.year}"
        / f"uf={uf}"
        / "data.parquet"
    )
    if destination.exists() and not force:
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    frame = gpd.read_file(source_path)
    frame.columns = [
        name.upper() if name != frame.geometry.name else name for name in frame.columns
    ]
    if "CD_SETOR" not in frame.columns:
        raise RuntimeError("CD_SETOR ausente na malha censitária")
    frame["CD_SETOR"] = frame["CD_SETOR"].astype(str)
    frame.to_parquet(destination, compression="zstd", index=False)
    _record_transform(
        data_dir,
        destination,
        dataset="census_sectors",
        year=resource.year,
        uf=uf,
        source_url=resource.url,
        source_path=source_path,
        rows=len(frame),
    )
    print(f"geoparquet {destination} ({len(frame):,} geometrias)")
    return destination


def sync_territory_sources(
    data_dir: Path,
    *,
    election_year: int,
    census_year: int,
    ufs: set[str],
    force: bool = False,
    verify_existing: bool = False,
) -> None:
    catalog = load_catalog()
    polling = resolve_resource(catalog["polling_places"], election_year)
    turnout = resolve_resource(catalog["section_turnout"], election_year)
    municipality_codes = resolve_resource(catalog["municipality_codes"], election_year)
    profiles = resolve_resources(catalog["electorate_profiles"], election_year, ufs=ufs)
    votes = resolve_resources(catalog["section_votes"], election_year, ufs=ufs)
    resources = [polling, turnout, municipality_codes, *profiles, *votes]
    archives = {
        item.url: download_resource(
            item, data_dir, force=force, verify_existing=verify_existing
        )
        for item in resources
    }

    transform_national_tse_by_uf(
        polling,
        archives[polling.url],
        data_dir,
        member_pattern=r"eleitorado_local_votacao_{year}\.csv",
        ufs=ufs,
        force=force,
    )
    transform_resource(
        catalog["section_turnout"],
        turnout,
        archives[turnout.url],
        data_dir,
        ufs=ufs,
        force=force,
    )
    for item in profiles:
        transform_resource(
            catalog["electorate_profiles"],
            item,
            archives[item.url],
            data_dir,
            ufs={item.uf},
            force=force,
        )
    for item in votes:
        transform_resource(
            catalog["section_votes"],
            item,
            archives[item.url],
            data_dir,
            ufs={item.uf},
            force=force,
        )
    transform_resource(
        catalog["municipality_codes"],
        municipality_codes,
        archives[municipality_codes.url],
        data_dir,
        include_brasil=True,
        force=force,
    )

    for dataset in CENSUS_SOURCES:
        resource = resolve_ibge_aggregate(dataset, census_year)
        archive = download_resource(
            resource, data_dir, force=force, verify_existing=verify_existing
        )
        for uf in ufs:
            transform_census_aggregate(resource, archive, data_dir, uf=uf, force=force)
    for uf in ufs:
        resource = resolve_ibge_mesh(uf, census_year)
        source = download_resource(resource, data_dir, force=force)
        transform_census_mesh(resource, source, data_dir, force=force)
