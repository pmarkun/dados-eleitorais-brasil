from __future__ import annotations

import hashlib
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from .ckan import USER_AGENT
from .manifest import load_manifest, save_manifest
from .models import RemoteResource


def sha256_file(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def validate_zip(path: Path) -> None:
    with zipfile.ZipFile(path) as archive:
        bad_member = archive.testzip()
    if bad_member:
        raise RuntimeError(f"ZIP inválido; primeiro membro com erro: {bad_member}")


def _head(url: str) -> dict[str, str]:
    request = urllib.request.Request(
        url, method="HEAD", headers={"User-Agent": USER_AGENT}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return {key.lower(): value for key, value in response.headers.items()}


def _record_download(
    resource: RemoteResource,
    data_dir: Path,
    destination: Path,
    headers: dict[str, str],
    logical_datasets: set[str],
) -> None:
    manifest = load_manifest(data_dir)
    current = manifest["downloads"].get(resource.url)
    current_datasets = set((current or {}).get("datasets", []))
    if (
        current
        and current.get("bytes") == destination.stat().st_size
        and current.get("sha256")
        and logical_datasets <= current_datasets
        and current.get("retained") is True
    ):
        return
    manifest["downloads"][resource.url] = {
        "datasets": sorted(logical_datasets | current_datasets),
        "year": resource.year,
        "path": str(destination.relative_to(data_dir)),
        "bytes": destination.stat().st_size,
        "sha256": sha256_file(destination),
        "etag": headers.get("etag"),
        "last_modified": headers.get("last-modified"),
        "retained": True,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }
    save_manifest(data_dir, manifest)


def download_resource(
    resource: RemoteResource,
    data_dir: Path,
    *,
    force: bool = False,
    verify_existing: bool = False,
    logical_datasets: set[str] | None = None,
) -> Path:
    destination = data_dir / "raw" / str(resource.year) / resource.filename
    destination.parent.mkdir(parents=True, exist_ok=True)
    part = destination.with_suffix(destination.suffix + ".part")
    headers = _head(resource.url)
    logical_datasets = logical_datasets or {resource.dataset}
    expected_size = int(headers.get("content-length", "0")) or None

    if destination.exists() and not force:
        if expected_size is None or destination.stat().st_size == expected_size:
            if verify_existing and destination.suffix.lower() == ".zip":
                validate_zip(destination)
            _record_download(resource, data_dir, destination, headers, logical_datasets)
            print(f"presente  {destination}")
            return destination
        print(f"tamanho divergente; baixando novamente: {destination}")

    if force:
        part.unlink(missing_ok=True)

    offset = part.stat().st_size if part.exists() else 0
    request_headers = {"User-Agent": USER_AGENT}
    if offset:
        request_headers["Range"] = f"bytes={offset}-"
    request = urllib.request.Request(resource.url, headers=request_headers)

    with urllib.request.urlopen(request, timeout=120) as response:
        status = getattr(response, "status", 200)
        if offset and status == 206:
            mode = "ab"
            total = expected_size
        else:
            mode = "wb"
            offset = 0
            total = int(response.headers.get("Content-Length", "0")) or expected_size

        written = offset
        next_report = written + 128 * 1024 * 1024
        with part.open(mode) as handle:
            while chunk := response.read(8 * 1024 * 1024):
                handle.write(chunk)
                written += len(chunk)
                if written >= next_report:
                    if total:
                        print(f"baixando  {resource.filename}: {written / total:.1%}")
                    else:
                        print(f"baixando  {resource.filename}: {written / 1e6:.0f} MB")
                    next_report += 128 * 1024 * 1024

    if expected_size is not None and part.stat().st_size != expected_size:
        raise RuntimeError(
            f"Download incompleto de {resource.filename}: "
            f"{part.stat().st_size} bytes, esperado {expected_size}"
        )
    if part.suffixes[-2:] == [".zip", ".part"] or resource.filename.lower().endswith(
        ".zip"
    ):
        validate_zip(part)
    part.replace(destination)

    _record_download(resource, data_dir, destination, headers, logical_datasets)
    print(f"baixado   {destination}")
    return destination
