from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


def load_manifest(data_dir: Path) -> dict:
    path = data_dir / "manifest.json"
    if not path.exists():
        return {"version": 2, "downloads": {}, "transforms": {}, "runs": []}
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["version"] = 2
    manifest.setdefault("downloads", {})
    manifest.setdefault("transforms", {})
    manifest.setdefault("runs", [])
    return manifest


def save_manifest(data_dir: Path, manifest: dict) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / "manifest.json"
    temp = path.with_suffix(".json.tmp")
    manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
    temp.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    temp.replace(path)
