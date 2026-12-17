"""Source zips -> one GeoParquet file, sorted by location."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

from tiger_parquet.registry import Dataset

ROW_GROUP_SIZE = 2048  # DuckDB's smallest; a city query then reads a few percent of a national file


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial")
    return con


def quote(value: object) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def source_view(con: duckdb.DuckDBPyConnection, zips: list[Path]) -> None:
    """`source`: the rows of every zip, columns as the Census Bureau has them, the shape in `geometry`."""
    parts = " UNION ALL BY NAME ".join(f"SELECT * FROM ST_Read({quote(f'/vsizip/{z}')})" for z in zips)
    con.execute(f"CREATE VIEW source AS SELECT * EXCLUDE (OGC_FID, geom), geom AS geometry FROM ({parts})")


def build(dataset: Dataset, zips: list[Path], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    con = connect()
    source_view(con, zips)
    con.execute("""CREATE TABLE sorted AS
        SELECT *, {'xmin': ST_XMin(geometry), 'ymin': ST_YMin(geometry),
                   'xmax': ST_XMax(geometry), 'ymax': ST_YMax(geometry)} AS bbox
        FROM source
        ORDER BY ST_Hilbert(geometry, {'min_x': -180, 'min_y': -90, 'max_x': 180, 'max_y': 90}::BOX_2D)""")
    options = f"FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE {ROW_GROUP_SIZE}"
    draft = out.with_suffix(".draft")
    con.execute(f"COPY sorted TO {quote(draft)} ({options})")
    # DuckDB's own `geo` metadata, plus what it leaves out: that `bbox` is the covering readers can filter on
    ((text,),) = con.execute(
        f"SELECT decode(value) FROM parquet_kv_metadata({quote(draft)}) WHERE decode(key) = 'geo'"
    ).fetchall()
    geo = json.loads(text)
    geo["version"] = "1.1.0"
    geo["columns"]["geometry"]["covering"] = {
        "bbox": {k: ["bbox", k] for k in ("xmin", "ymin", "xmax", "ymax")}
    }
    con.execute(f"""COPY sorted TO {quote(out)}
        ({options}, GEOPARQUET_VERSION 'NONE', KV_METADATA {{geo: {quote(json.dumps(geo))}}})""")
    draft.unlink()
