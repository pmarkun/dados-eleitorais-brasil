from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from .catalog import load_catalog
from .ckan import DiscoveryError, resolve_resource
from .database import build_database
from .download import download_resource
from .documentation import generate_documentation
from .manifest import load_manifest, save_manifest
from .selectors import parse_names, parse_ufs, parse_years
from .transform import transform_resource


def _common(parser: argparse.ArgumentParser, *, data_dir: bool = True) -> None:
    parser.add_argument(
        "--years", required=True, help="Ex.: 2024, 2020,2024 ou 2018:2024:2"
    )
    parser.add_argument(
        "--datasets",
        default="candidates,votes,revenues,expenses",
        help="Lista separada por vírgulas ou 'all'",
    )
    parser.add_argument("--catalog", type=Path, help="Catálogo TOML alternativo")
    if data_dir:
        parser.add_argument(
            "--data-dir",
            type=Path,
            default=Path(os.environ.get("TSE_DATA_DIR", "data")),
            help="Raiz para raw/, parquet/ e manifest.json",
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tse-eleicoes", description="Pipeline reproduzível de dados do TSE"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    catalog = sub.add_parser("catalog", help="Lista datasets lógicos configurados")
    catalog.add_argument("--catalog", type=Path)

    listing = sub.add_parser("list", help="Resolve e lista recursos oficiais por ano")
    _common(listing, data_dir=False)

    download = sub.add_parser("download", help="Baixa e valida ZIPs oficiais")
    _common(download)
    download.add_argument("--force", action="store_true")
    download.add_argument("--verify-existing", action="store_true")

    transform = sub.add_parser(
        "transform", help="Converte membros CSV dos ZIPs em Parquet ZSTD"
    )
    _common(transform)
    transform.add_argument(
        "--ufs", default="all", help="Ex.: SP,RJ; padrão: todas, sem BRASIL"
    )
    transform.add_argument(
        "--include-brasil",
        action="store_true",
        help="Inclui também arquivos *_BRASIL.csv",
    )
    transform.add_argument("--force", action="store_true")
    transform.add_argument(
        "--cleanup-raw", action="store_true", help="Remove ZIPs após sucesso"
    )

    sync = sub.add_parser("sync", help="Resolve, baixa e transforma em uma execução")
    _common(sync)
    sync.add_argument(
        "--ufs", default="all", help="Ex.: SP,RJ; padrão: todas, sem BRASIL"
    )
    sync.add_argument("--include-brasil", action="store_true")
    sync.add_argument("--force", action="store_true")
    sync.add_argument("--verify-existing", action="store_true")
    sync.add_argument(
        "--keep-raw", action="store_true", help="Preserva ZIPs após a transformação"
    )

    docs = sub.add_parser("docs", help="Gera documentação Markdown e JSON dos Parquets")
    docs.add_argument(
        "--data-dir",
        type=Path,
        default=Path(os.environ.get("TSE_DATA_DIR", "data")),
    )

    database = sub.add_parser(
        "database", help="Gera eleicoes.duckdb com views sobre os Parquets"
    )
    database.add_argument(
        "--data-dir",
        type=Path,
        default=Path(os.environ.get("TSE_DATA_DIR", "data")),
    )
    return parser


def _selection(args):
    catalog = load_catalog(args.catalog)
    years = parse_years(args.years)
    names = parse_names(args.datasets, set(catalog))
    return catalog, years, names


def _resolve(catalog, years, names):
    resources = []
    for year in years:
        for name in names:
            resources.append((catalog[name], resolve_resource(catalog[name], year)))
    return resources


def _list_resources(catalog, years, names) -> int:
    unavailable = 0
    for year in years:
        for name in names:
            spec = catalog[name]
            try:
                resource = resolve_resource(spec, year)
            except DiscoveryError as exc:
                unavailable += 1
                print(f"{year}  {name:12}  indisponível")
                print(f"      motivo: {exc}")
                continue
            print(f"{resource.year}  {spec.name:12}  {resource.resource_name}")
            print(f"      pacote: {resource.package}")
            print(f"      url:    {resource.url}")
    return 1 if unavailable else 0


def _cleanup_archives(data_dir: Path, archives: dict[str, Path]) -> None:
    manifest = load_manifest(data_dir)
    removed_at = datetime.now(timezone.utc).isoformat()
    for url, archive in archives.items():
        if archive.exists() or archive.is_symlink():
            archive.unlink()
            print(f"removido  {archive}")
        record = manifest["downloads"].setdefault(url, {})
        record["retained"] = False
        record["removed_at"] = removed_at
        parent = archive.parent
        if parent.exists() and not any(parent.iterdir()):
            parent.rmdir()
    save_manifest(data_dir, manifest)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "catalog":
            for name, spec in load_catalog(args.catalog).items():
                outputs = ", ".join(output.name for output in spec.outputs)
                print(f"{name:12} {spec.label} [{outputs}]")
            return 0

        if args.command == "docs":
            generate_documentation(args.data_dir.expanduser().resolve())
            return 0

        if args.command == "database":
            build_database(args.data_dir.expanduser().resolve())
            return 0

        catalog, years, names = _selection(args)
        if args.command == "list":
            return _list_resources(catalog, years, names)

        resolved = _resolve(catalog, years, names)

        data_dir = args.data_dir.expanduser().resolve()
        # Revenues and expenses share the same archive; handle each URL once.
        archives: dict[str, Path] = {}
        if args.command in {"download", "sync"}:
            groups: dict[str, list] = {}
            for spec, resource in resolved:
                groups.setdefault(resource.url, []).append(resource)
            for url, resources in groups.items():
                resource = resources[0]
                archives[url] = download_resource(
                    resource,
                    data_dir,
                    force=args.force,
                    verify_existing=getattr(args, "verify_existing", False),
                    logical_datasets={item.dataset for item in resources},
                )
        else:
            for spec, resource in resolved:
                archives[resource.url] = (
                    data_dir / "raw" / str(resource.year) / resource.filename
                )

        if args.command == "download":
            return 0

        ufs = parse_ufs(args.ufs)
        for spec, resource in resolved:
            transform_resource(
                spec,
                resource,
                archives[resource.url],
                data_dir,
                ufs=ufs,
                include_brasil=args.include_brasil,
                force=args.force,
            )
        cleanup = (args.command == "sync" and not args.keep_raw) or (
            args.command == "transform" and args.cleanup_raw
        )
        if cleanup:
            _cleanup_archives(data_dir, archives)
        if args.command == "sync":
            generate_documentation(data_dir)
            build_database(data_dir)
        return 0
    except (ValueError, DiscoveryError, FileNotFoundError, RuntimeError) as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
