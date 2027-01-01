"""tiger.ddb: a small DuckDB database with a view on each layer's files, so that a query needs no file names.

The views name every file. With a wildcard, DuckDB lists each folder first, and Hugging Face answers only 500 such
requests in five minutes without a token: fewer than a layer with a file per county needs.
"""

from __future__ import annotations

import json
from pathlib import Path

from tiger_parquet.convert import connect, quote
from tiger_parquet.sources import NATION

NAME = "tiger.ddb"


def files(meta: dict, base: str) -> str:
    """SQL for the addresses of a layer's files. Built from the FIPS codes, which keeps the database small."""
    published = meta["files"]
    first = published[0]
    if first["area"] == NATION:
        return quote(f"{base}/{first['path']}")
    suffix = first["path"].rsplit("_", 1)[1]
    county = " || '/county=' || a[3:5]" if len(first["area"]) == 5 else ""
    codes = quote(",".join(f["area"] for f in published))
    return (
        f"[{quote(f'{base}/{meta["layer"]}/state=')} || a[1:2]{county} || '/tl_{meta['year']}_' || a || "
        f"{quote('_' + suffix)} for a in string_split({codes}, ',')]"
    )


def build_database(metadata: Path, base: str, out: Path) -> int:
    """A view for each layer whose metadata is in the folder. `base` is where the files are. Returns how many."""
    layers = [m for p in sorted(metadata.glob("*.json")) if (m := json.loads(p.read_text()))["files"]]
    out.unlink(missing_ok=True)
    con = connect()
    con.execute(f"ATTACH {quote(out)} AS tiger")
    for meta in layers:
        source = files(meta, base)
        (paths,) = con.execute(f"SELECT {source}").fetchone()
        if (paths if isinstance(paths, list) else [paths]) != [f"{base}/{f['path']}" for f in meta["files"]]:
            raise ValueError(f"{meta['layer']}: the file names do not follow from the FIPS codes")
        # text, so that state 01 keeps its zero
        folders = "true, hive_types_autocast = false" if isinstance(paths, list) else "false"
        view = f'tiger."{meta["layer"].lower()}"'
        con.execute(f"CREATE VIEW {view} AS FROM read_parquet({source}, hive_partitioning = {folders})")
        con.execute(f"COMMENT ON VIEW {view} IS {quote(meta['title'] + ': ' + meta['description'])}")
    con.execute("DETACH tiger")
    return len(layers)
