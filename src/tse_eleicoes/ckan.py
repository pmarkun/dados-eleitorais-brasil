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


def resolve_resource(spec: DatasetSpec, year: int) -> RemoteResource:
    package = spec.package_for(year)
    url = f"{CKAN_API}/package_show?{urllib.parse.urlencode({'id': package})}"
    try:
        data = _get_json(url)
    except urllib.error.HTTPError as exc:
        raise DiscoveryError(
            f"Pacote CKAN não encontrado para {spec.name}/{year}: {package}"
        ) from exc

    for pattern in spec.resource_patterns:
        regex = re.compile(pattern, re.IGNORECASE)
        for resource in data.get("resources", []):
            if regex.search(resource.get("name", "")):
                resource_url = resource.get("url", "")
                if not resource_url.startswith("https://cdn.tse.jus.br/"):
                    raise DiscoveryError(
                        f"URL inesperada no catálogo do TSE: {resource_url}"
                    )
                return RemoteResource(
                    dataset=spec.name,
                    year=year,
                    package=package,
                    package_title=data.get("title", package),
                    resource_name=resource.get("name", ""),
                    url=resource_url,
                    format=resource.get("format", ""),
                )
    names = ", ".join(
        resource.get("name", "") for resource in data.get("resources", [])
    )
    raise DiscoveryError(
        f"Recurso de {spec.name}/{year} não encontrado em {package}. Recursos: {names}"
    )
