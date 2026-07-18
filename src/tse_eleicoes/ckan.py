from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request

from .models import DatasetSpec, RemoteResource


CKAN_API = "https://dadosabertos.tse.jus.br/api/3/action"
USER_AGENT = "tse-eleicoes/0.1 (+https://dadosabertos.tse.jus.br/)"


class DiscoveryError(RuntimeError):
    pass


def _get_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = json.load(response)
    if not payload.get("success"):
        raise DiscoveryError(f"A API CKAN retornou falha para {url}")
    return payload["result"]


def resolve_resources(
    spec: DatasetSpec, year: int, *, ufs: set[str] | None = None
) -> list[RemoteResource]:
    package = spec.package_for(year)
    url = f"{CKAN_API}/package_show?{urllib.parse.urlencode({'id': package})}"
    try:
        data = _get_json(url)
    except urllib.error.HTTPError as exc:
        raise DiscoveryError(
            f"Pacote CKAN não encontrado para {spec.name}/{year}: {package}"
        ) from exc

    scopes: list[str | None]
    if spec.resource_scope == "per_uf":
        if not ufs:
            raise DiscoveryError(
                f"O dataset {spec.name} exige uma seleção explícita de UFs"
            )
        scopes = sorted(ufs)
    elif spec.resource_scope == "single":
        scopes = [None]
    else:
        raise DiscoveryError(
            f"Escopo de recurso desconhecido em {spec.name}: {spec.resource_scope}"
        )

    found: list[RemoteResource] = []
    resources = data.get("resources", [])
    for uf in scopes:
        matched = None
        for pattern in spec.resource_patterns:
            rendered = pattern.format(uf=uf or "", year=year)
            regex = re.compile(rendered, re.IGNORECASE)
            matched = next(
                (item for item in resources if regex.search(item.get("name", ""))),
                None,
            )
            if matched:
                break
        if matched:
            resource = matched
            if resource:
                resource_url = resource.get("url", "")
                if not resource_url.startswith("https://cdn.tse.jus.br/"):
                    raise DiscoveryError(
                        f"URL inesperada no catálogo do TSE: {resource_url}"
                    )
                found.append(
                    RemoteResource(
                        dataset=spec.name,
                        year=year,
                        package=package,
                        package_title=data.get("title", package),
                        resource_name=resource.get("name", ""),
                        url=resource_url,
                        format=resource.get("format", ""),
                        uf=uf,
                    )
                )
                continue
        names = ", ".join(resource.get("name", "") for resource in resources)
        scope = f"/{uf}" if uf else ""
        raise DiscoveryError(
            f"Recurso de {spec.name}/{year}{scope} não encontrado em {package}. "
            f"Recursos: {names}"
        )
    return found


def resolve_resource(spec: DatasetSpec, year: int) -> RemoteResource:
    resources = resolve_resources(spec, year)
    if len(resources) != 1:
        raise DiscoveryError(
            f"Esperado um recurso para {spec.name}/{year}, obtidos {len(resources)}"
        )
    return resources[0]
