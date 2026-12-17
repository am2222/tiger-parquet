"""What is published beside each file, and the upload."""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import urllib.error
import urllib.request
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from tiger_parquet.convert import connect, quote
from tiger_parquet.registry import Dataset
from tiger_parquet.sources import SourceFile, column_definitions

REGION = "us-west-2"
OURS = {
    "geometry": "Shape, in NAD83 (EPSG:4269), longitude before latitude.",
    "bbox": "Bounding box of the shape, in degrees. Filter on it to read only the part of the file you need.",
}


def describe(dataset: Dataset, year: int, files: list[SourceFile], zips: list[Path], parquet: Path) -> dict:
    con = connect()
    source = quote(parquet)
    meanings = {**column_definitions(zips[0]), **dataset.columns, **OURS}
    columns = [
        {"name": r[0], "type": r[1], "description": meanings.get(r[0], "")}
        for r in con.execute(f"DESCRIBE FROM {source}").fetchall()
    ]
    if unknown := [c["name"] for c in columns if not c["description"]]:
        raise ValueError(
            f"{dataset.name}: no definition for {', '.join(unknown)}; add it with columns={{...}}"
        )
    plain = [c["name"] for c in columns if c["name"] not in OURS]
    example = con.execute(f"""SELECT {", ".join(f'"{c}"' for c in plain)} FROM {source}
        ORDER BY "{dataset.id}" LIMIT 1""").fetchone()
    with parquet.open("rb") as f:
        sha256 = hashlib.file_digest(f, "sha256").hexdigest()
    return {
        "layer": dataset.name,
        "product": dataset.product,
        "year": year,
        "title": dataset.title,
        "description": dataset.description,
        "id": dataset.id,
        "key": dataset.data_key(year),
        "rows": con.execute(f"SELECT count(*) FROM {source}").fetchone()[0],
        "bytes": parquet.stat().st_size,
        "sha256": sha256,
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "columns": columns,
        "example": dict(zip(plain, example, strict=True)),
        "sources": [asdict(f) for f in files],
    }


def published(bucket: str, dataset: Dataset, year: int) -> dict | None:
    """The metadata of the file now in the bucket, None when there is none."""
    url = f"https://{bucket}.s3.{REGION}.amazonaws.com/{dataset.metadata_key(year)}"
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def is_current(meta: dict | None, files: list[SourceFile]) -> bool:
    return meta is not None and meta["sources"] == [asdict(f) for f in files]


def publish(bucket: str, dataset: Dataset, year: int, parquet: Path, meta: dict, run=subprocess.run) -> None:
    """The data, then its metadata: if the upload stops halfway, the next run still sees the old metadata and redoes it."""
    with tempfile.TemporaryDirectory() as tmp:
        sidecar = Path(tmp) / "metadata.json"
        sidecar.write_text(json.dumps(meta, indent=2))
        for path, key, kind in (
            (parquet, dataset.data_key(year), "application/vnd.apache.parquet"),
            (sidecar, dataset.metadata_key(year), "application/json"),
        ):
            run(
                [
                    "aws",
                    "s3",
                    "cp",
                    str(path),
                    f"s3://{bucket}/{key}",
                    "--content-type",
                    kind,
                    "--region",
                    REGION,
                    "--only-show-errors",
                ],
                check=True,
            )
