"""Is a built file the same data as the Census file? Every problem is reported; none means it can be published."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import duckdb

from tiger_parquet.convert import columns, connect, parquet_file, source_view
from tiger_parquet.registry import Layer
from tiger_parquet.sources import dbf_rows


def fingerprint(con: duckdb.DuckDBPyConnection, view: str, names: Sequence[str]) -> tuple[int, int]:
    """The row count, and a sum over all values and shapes that does not depend on the order of the rows."""
    values = ", ".join("ST_AsWKB(geometry)" if n == "geometry" else f'"{n}"' for n in names)
    return con.execute(f"SELECT count(*), sum(hash({values})::HUGEINT) FROM {view}").fetchone()


def check(layer: Layer, zip_path: Path, parquet: Path) -> list[str]:
    con = connect()
    source_view(con, zip_path)
    con.execute(f"CREATE VIEW built AS FROM {parquet_file(parquet)}")
    want, have = columns(con, "source"), columns(con, "built")
    have.pop("bbox", None)
    if want != have:
        return [f"columns differ from the source: {sorted(set(want.items()) ^ set(have.items()))}"]
    problems = [f"no key column {k}" for k in layer.key if k not in have]
    rows, contents = fingerprint(con, "built", list(want))
    expected = dbf_rows(zip_path)  # read without DuckDB, so it can check DuckDB
    if rows != expected:
        problems.append(f"{rows:,} rows, the source file has {expected:,}")
    elif contents != fingerprint(con, "source", list(want))[1]:
        problems.append("values or shapes differ from the source")
    return problems
