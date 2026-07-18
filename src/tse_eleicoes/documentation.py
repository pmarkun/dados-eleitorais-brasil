from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pyarrow.parquet as pq

from .manifest import load_manifest
from .schema import description_for


FAMILIES = {
    "candidates": "parquet/candidates",
    "votes": "parquet/votes",
    "revenues": "parquet/revenues",
    "expenses_contracted": "parquet/expenses/type=contracted",
    "expenses_paid": "parquet/expenses/type=paid",
    "polling_places": "parquet/polling_places",
    "electorate_profiles": "parquet/electorate_profiles",
    "section_votes": "parquet/section_votes",
    "section_turnout": "parquet/section_turnout",
    "municipality_codes": "parquet/municipality_codes",
    "census_basic": "parquet/census_basic",
    "census_demography": "parquet/census_demography",
    "census_race": "parquet/census_race",
    "census_literacy": "parquet/census_literacy",
    "census_households": "parquet/census_households",
    "census_services": "parquet/census_services",
    "census_surroundings": "parquet/census_surroundings",
    "census_income": "parquet/census_income",
    "census_sectors": "parquet/census_sectors",
    "polling_sites": "parquet/polling_sites",
    "sector_site_assignments": "parquet/sector_site_assignments",
    "site_demographic_profiles": "parquet/site_demographic_profiles",
    "site_context_indicators": "parquet/site_context_indicators",
    "site_profile_comparison": "parquet/site_profile_comparison",
    "site_turnout": "parquet/site_turnout",
    "site_vote_results": "parquet/site_vote_results",
}

GRAINS = {
    "candidates": "Uma candidatura por eleição e unidade eleitoral.",
    "votes": "Votos nominais por candidato, município e zona eleitoral.",
    "revenues": "Um registro de receita de campanha.",
    "expenses_contracted": "Uma despesa contratada pelo prestador de contas.",
    "expenses_paid": "Um pagamento associado a uma despesa contratada.",
    "polling_places": "Uma seção vinculada a um local de votação.",
    "electorate_profiles": "Um estrato demográfico do eleitorado de uma seção.",
    "section_votes": "Votos de um votável em uma seção eleitoral.",
    "section_turnout": "Apuração de um cargo em uma seção eleitoral.",
    "municipality_codes": "Uma correspondência oficial entre município TSE e IBGE.",
    "census_basic": "Agregados básicos de um setor censitário.",
    "census_demography": "Agregados de idade e sexo de um setor censitário.",
    "census_race": "Agregados de raça ou cor de um setor censitário.",
    "census_literacy": "Agregados de alfabetização de um setor censitário.",
    "census_households": "Características dos domicílios de um setor censitário.",
    "census_services": "Serviços dos domicílios de um setor censitário.",
    "census_surroundings": "Características urbanísticas do entorno de um setor.",
    "census_income": "Rendimento da pessoa responsável por setor censitário.",
    "census_sectors": "Uma geometria de setor censitário definitivo de 2022.",
    "polling_sites": "Um sítio físico válido, possivelmente reunindo locais coincidentes.",
    "sector_site_assignments": "Um setor inteiro associado ao sítio mais próximo no município.",
    "site_demographic_profiles": "Uma categoria demográfica por sítio e fonte.",
    "site_context_indicators": "Um indicador contextual auditável por sítio.",
    "site_profile_comparison": "Uma métrica de discrepância por sítio e dimensão.",
    "site_turnout": "Participação e abstenção agregadas por sítio.",
    "site_vote_results": "Votação agregada por sítio e votável.",
}

JOINS = {
    "candidates": "year + SQ_CANDIDATO",
    "votes": "year + SQ_CANDIDATO",
    "revenues": "year + SQ_CANDIDATO; finanças por SQ_PRESTADOR_CONTAS",
    "expenses_contracted": "year + SQ_CANDIDATO; pagamentos por SQ_PRESTADOR_CONTAS + SQ_DESPESA",
    "expenses_paid": "year + SQ_PRESTADOR_CONTAS + SQ_DESPESA",
    "polling_places": "year + SG_UF + CD_MUNICIPIO + NR_ZONA + NR_LOCAL_VOTACAO + NR_SECAO",
    "electorate_profiles": "year + SG_UF + CD_MUNICIPIO + NR_ZONA + NR_LOCAL_VOTACAO + NR_SECAO",
    "section_votes": "year + SG_UF + CD_MUNICIPIO + NR_ZONA + NR_LOCAL_VOTACAO + NR_SECAO",
    "section_turnout": "year + SG_UF + CD_MUNICIPIO + NR_ZONA + NR_LOCAL_VOTACAO + NR_SECAO",
    "municipality_codes": "CD_MUNICIPIO_TSE + SG_UF",
    "census_basic": "CD_SETOR",
    "census_demography": "CD_SETOR",
    "census_race": "CD_SETOR",
    "census_literacy": "CD_SETOR",
    "census_households": "CD_SETOR",
    "census_services": "CD_SETOR",
    "census_surroundings": "CD_SETOR",
    "census_income": "CD_SETOR",
    "census_sectors": "CD_SETOR",
    "polling_sites": "site_id",
    "sector_site_assignments": "CD_SETOR + site_id",
    "site_demographic_profiles": "site_id + source + dimension + category",
    "site_context_indicators": "site_id + source + dimension + indicator",
    "site_profile_comparison": "site_id + dimension",
    "site_turnout": "site_id",
    "site_vote_results": "site_id + CD_CARGO + NR_VOTAVEL + SQ_CANDIDATO",
}


def _partition(path: Path, prefix: str) -> str | None:
    for part in path.parts:
        if part.startswith(prefix + "="):
            return part.split("=", 1)[1]
    return None


def generate_documentation(data_dir: Path) -> tuple[Path, Path]:
    manifest = load_manifest(data_dir)
    generated_at = datetime.now(timezone.utc).isoformat()
    payload = {"schema_version": 2, "generated_at": generated_at, "datasets": {}}

    for family, relative_root in FAMILIES.items():
        files = sorted((data_dir / relative_root).rglob("*.parquet"))
        columns: dict[str, dict] = {}
        years: set[int] = set()
        ufs: set[str] = set()
        rows = 0
        size = 0
        for path in files:
            metadata = pq.read_metadata(path)
            schema = pq.read_schema(path)
            rows += metadata.num_rows
            size += path.stat().st_size
            year = (
                _partition(path, "year")
                or _partition(path, "election_year")
                or _partition(path, "census_year")
            )
            uf = _partition(path, "uf")
            if year:
                years.add(int(year))
            if uf:
                ufs.add(uf)
            for field in schema:
                entry = columns.setdefault(
                    field.name,
                    {
                        "types": set(),
                        "nullable": field.nullable,
                        "years": set(),
                        "description": description_for(field.name),
                    },
                )
                entry["types"].add(str(field.type))
                if year:
                    entry["years"].add(int(year))

        serialized_columns = []
        for name, entry in sorted(columns.items()):
            serialized_columns.append(
                {
                    "name": name,
                    "types": sorted(entry["types"]),
                    "nullable": entry["nullable"],
                    "years": sorted(entry["years"]),
                    "description": entry["description"],
                }
            )
        payload["datasets"][family] = {
            "path": relative_root,
            "grain": GRAINS[family],
            "join_keys": JOINS[family],
            "files": len(files),
            "rows": rows,
            "bytes": size,
            "years": sorted(years),
            "ufs": sorted(ufs),
            "columns": serialized_columns,
        }

    output_dir = data_dir / "documentation"
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "parquets.schema.json"
    json_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    lines = [
        "# Dicionário dos Parquets eleitorais",
        "",
        f"Gerado automaticamente em `{generated_at}` a partir dos arquivos presentes.",
        "",
        "Os arquivos usam compressão ZSTD e particionamento Hive por `year` e `uf`. ",
        "Os consolidados `BRASIL` não são gravados por padrão para evitar duplicação.",
        "",
    ]
    for family, dataset in payload["datasets"].items():
        lines.extend(
            [
                f"## {family}",
                "",
                f"- Caminho: `{dataset['path']}`",
                f"- Granularidade: {dataset['grain']}",
                f"- Chaves de junção: `{dataset['join_keys']}`",
                f"- Cobertura: anos {dataset['years'] or 'nenhum'}, {len(dataset['ufs'])} UFs, {dataset['rows']:,} linhas",
                f"- Armazenamento: {dataset['bytes'] / 1_000_000:.1f} MB em {dataset['files']} arquivos",
                "",
                "| Coluna | Tipo | Anos | Descrição |",
                "|---|---|---|---|",
            ]
        )
        for column in dataset["columns"]:
            description = column["description"].replace("|", "\\|")
            lines.append(
                f"| `{column['name']}` | `{', '.join(column['types'])}` | "
                f"{', '.join(map(str, column['years']))} | {description} |"
            )
        lines.append("")

    lines.extend(
        [
            "## Views DuckDB",
            "",
            "As views de fonte têm os mesmos nomes das famílias Parquet documentadas acima.",
            "As views analíticas são `candidate_vote_totals`, `candidate_finances` e `candidate_metrics`.",
            "`candidate_finances` considera prestações FINAL e REGULARIZAÇÃO DA OMISSÃO e exclui versões parciais.",
            "Receitas, despesas contratadas e pagamentos são agregados separadamente antes da junção.",
            "",
            f"Manifesto consultado: versão {manifest.get('version', 2)}.",
        ]
    )
    markdown_path = output_dir / "parquets.md"
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"docs      {markdown_path}")
    print(f"docs      {json_path}")
    return markdown_path, json_path
