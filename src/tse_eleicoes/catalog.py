from __future__ import annotations

import tomllib
from importlib import resources
from pathlib import Path

from .models import DatasetSpec, OutputSpec


def default_catalog_path() -> Path:
    root_catalog = Path.cwd() / "catalog.toml"
    if root_catalog.exists():
        return root_catalog
    packaged = resources.files("tse_eleicoes").joinpath("catalog.toml")
    return Path(str(packaged))


def load_catalog(path: str | Path | None = None) -> dict[str, DatasetSpec]:
    catalog_path = Path(path) if path else default_catalog_path()
    with catalog_path.open("rb") as handle:
        raw = tomllib.load(handle)

    result: dict[str, DatasetSpec] = {}
    for name, item in raw.get("datasets", {}).items():
        outputs = tuple(
            OutputSpec(name=entry["name"], member_pattern=entry["member_pattern"])
            for entry in item.get("outputs", [])
        )
        if not outputs:
            raise ValueError(f"Dataset {name!r} não possui outputs no catálogo")
        result[name] = DatasetSpec(
            name=name,
            label=item["label"],
            package=item["package"],
            package_overrides={
                str(k): v for k, v in item.get("package_overrides", {}).items()
            },
            resource_patterns=tuple(item["resource_patterns"]),
            outputs=outputs,
            resource_scope=item.get("resource_scope", "single"),
            included_in_all=item.get("included_in_all", True),
        )
    return result
