"""What is published beside each layer, and the upload to Hugging Face."""

from __future__ import annotations

import hashlib
import json
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from huggingface_hub import CommitOperationAdd, HfApi
from huggingface_hub.errors import HfHubHTTPError, RemoteEntryNotFoundError

from tiger_parquet.convert import columns, connect, parquet_file
from tiger_parquet.registry import Layer, release
from tiger_parquet.sources import ROOT, Part, column_definitions

OURS = {
    "geometry": "Shape, in NAD83 (EPSG:4269), longitude before latitude.",
    "bbox": "Bounding box of the shape, in degrees. Filter on it to read only the part of the file you need.",
}


def describe_layer(layer: Layer, year: int, zip_path: Path, parquet: Path, expected: int) -> dict:
    """The part of the metadata that all files of a layer share."""
    con = connect()
    source = parquet_file(parquet)
    meanings = {**column_definitions(zip_path), **layer.columns, **OURS}
    described = [
        {"name": name, "type": kind, "description": meanings.get(name, "")}
        for name, kind in columns(con, f"FROM {source}").items()
    ]
    if unknown := [c["name"] for c in described if not c["description"]]:
        raise ValueError(f"{layer.name}: no definition for {', '.join(unknown)}; add it with columns={{...}}")
    plain = [c["name"] for c in described if c["name"] not in ("geometry", "bbox")]
    order = ", ".join(f'"{k}"' for k in layer.key)
    example = con.execute(
        f"SELECT {', '.join(f'"{c}"' for c in plain)} FROM {source} ORDER BY {order} LIMIT 1"
    ).fetchone()
    return {
        "layer": layer.name,
        "year": year,
        "title": layer.title,
        "description": layer.description,
        "key": list(layer.key),
        "source": f"{ROOT}{release(year)}/{layer.name}/",
        "expected_files": expected,
        "columns": described,
        "example": dict(zip(plain, example, strict=True)) if example else {},
    }


def describe_file(part: Part, parquet: Path) -> dict:
    with parquet.open("rb") as f:
        sha256 = hashlib.file_digest(f, "sha256").hexdigest()
    ((rows,),) = connect().execute(f"SELECT count(*) FROM {parquet_file(parquet)}").fetchall()
    return {
        "area": part.area,
        "path": part.key,
        "rows": rows,
        "bytes": parquet.stat().st_size,
        "sha256": sha256,
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": part.source.name,
        "modified": part.source.modified,
    }


def is_current(meta: dict | None, part: Part) -> bool:
    return any(
        f["path"] == part.key and f["modified"] == part.source.modified for f in (meta or {}).get("files", [])
    )


def merge(old: dict | None, shared: dict, files: list[dict], parts: list[Part]) -> dict:
    """The metadata after `files` are added: files of other parts stay, files Census no longer has are dropped."""
    by_path = {f["path"]: f for f in [*(old or {}).get("files", []), *files]}
    return {**shared, "files": [by_path[p.key] for p in parts if p.key in by_path]}


def published(api: HfApi, repo: str, layer: Layer) -> dict | None:
    """The metadata of the layer now in the repository, None when there is none."""
    with tempfile.TemporaryDirectory() as tmp:
        try:
            path = api.hf_hub_download(repo, layer.metadata_key, repo_type="dataset", local_dir=tmp)
        except RemoteEntryNotFoundError:
            return None
        return json.loads(Path(path).read_text())


def upload(api: HfApi, repo: str, layer: Layer, meta: dict, files: dict[str, Path], wait: float = 10) -> None:
    """One commit with the files and the metadata that describes them, so the two always match."""
    message = f"{layer.name}: {len(files)} file{'s' if len(files) != 1 else ''}"
    for attempt in range(1, 6):
        text = json.dumps(meta, indent=1).encode()
        operations = [
            *(CommitOperationAdd(key, path) for key, path in files.items()),
            CommitOperationAdd(layer.metadata_key, text),
        ]
        try:
            api.create_commit(repo, operations, commit_message=message, repo_type="dataset")
            return
        except HfHubHTTPError as e:  # another layer committed at the same moment
            if attempt == 5 or e.response is None or e.response.status_code not in (409, 412):
                raise
            time.sleep(wait * attempt)
