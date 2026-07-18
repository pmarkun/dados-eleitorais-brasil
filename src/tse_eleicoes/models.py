from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class OutputSpec:
    name: str
    member_pattern: str


@dataclass(frozen=True)
class DatasetSpec:
    name: str
    label: str
    package: str
    package_overrides: dict[str, str]
    resource_patterns: tuple[str, ...]
    outputs: tuple[OutputSpec, ...]
    resource_scope: str = "single"
    included_in_all: bool = True

    def package_for(self, year: int) -> str:
        return self.package_overrides.get(str(year), self.package.format(year=year))


@dataclass(frozen=True)
class RemoteResource:
    dataset: str
    year: int
    package: str
    package_title: str
    resource_name: str
    url: str
    format: str
    uf: str | None = None

    @property
    def filename(self) -> str:
        return Path(self.url.split("?", 1)[0]).name
