"""A Census zip -> a Parquet file. Shapes make it GeoParquet sorted by location; a table is sorted by its key."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

from tiger_parquet.registry import Layer

ROW_GROUP_SIZE = 2048  # DuckDB's smallest, so that an area query reads little
MAX_ROW_GROUPS = 50  # every row group a query reads is an HTTP request, and Hugging Face limits those
TABLE_ROW_GROUP_SIZE = 122_880


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial; SET preserve_insertion_order = true")
    return con


def quote(value: object) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def parquet_file(path: Path) -> str:
    """Only what is in the file: without this, DuckDB adds the folders in its path as columns."""
    return f"read_parquet({quote(path)}, hive_partitioning = false)"


def columns(con: duckdb.DuckDBPyConnection, relation: str) -> dict[str, str]:
    return {r[0]: r[1] for r in con.execute(f"DESCRIBE {relation}").fetchall()}


def source_view(con: duckdb.DuckDBPyConnection, zip_path: Path) -> None:
    """`source`: the rows of a zip, columns as the Census Bureau has them, the shape in `geometry`."""
    file = f"ST_Read({quote(f'/vsizip/{zip_path}')})"
    have = columns(con, f"FROM {file}")
    drop = ", ".join(c for c in ("OGC_FID", "geom") if c in have)
    shape = ", geom AS geometry" if "geom" in have else ""
    con.execute(f"CREATE VIEW source AS SELECT * EXCLUDE ({drop}){shape} FROM {file}")


def build(layer: Layer, zip_path: Path, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    con = connect()
    source_view(con, zip_path)
    if "geometry" not in columns(con, "source"):
        key = ", ".join(f'"{k}"' for k in layer.key)
        con.execute(f"""COPY (FROM source ORDER BY {key}) TO {quote(out)}
            (FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE {TABLE_ROW_GROUP_SIZE})""")
        return
    con.execute("""CREATE TABLE sorted AS
        SELECT *, {'xmin': ST_XMin(geometry), 'ymin': ST_YMin(geometry),
                   'xmax': ST_XMax(geometry), 'ymax': ST_YMax(geometry)} AS bbox
        FROM source
        ORDER BY ST_Hilbert(geometry, {'min_x': -180, 'min_y': -90, 'max_x': 180, 'max_y': 90}::BOX_2D)""")
    ((rows,),) = con.execute("SELECT count(*) FROM sorted").fetchall()
    vectors = max(1, -(-rows // (ROW_GROUP_SIZE * MAX_ROW_GROUPS)))
    options = f"FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE {ROW_GROUP_SIZE * vectors}"
    # DuckDB's own `geo` metadata, plus what it leaves out: that `bbox` is the covering readers can filter on
    draft = out.with_suffix(".draft")
    con.execute(f"COPY sorted TO {quote(draft)} ({options})")
    ((text,),) = con.execute(
        f"SELECT decode(value) FROM parquet_kv_metadata({quote(draft)}) WHERE decode(key) = 'geo'"
    ).fetchall()
    geo = json.loads(text)
    geo["version"] = "1.1.0"
    geo["columns"]["geometry"]["covering"] = {
        "bbox": {k: ["bbox", k] for k in ("xmin", "ymin", "xmax", "ymax")}
    }
    draft.unlink()
    con.execute(f"""COPY sorted TO {quote(out)}
        ({options}, GEOPARQUET_VERSION 'NONE', KV_METADATA {{geo: {quote(json.dumps(geo))}}})""")
