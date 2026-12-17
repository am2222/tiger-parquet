"""Is a built file complete and correct? Every problem is reported; none means it can be published."""

from __future__ import annotations

from pathlib import Path

from tiger_parquet.convert import connect, quote, source_view
from tiger_parquet.registry import Dataset
from tiger_parquet.sources import dbf_rows

Box = tuple[float, float, float, float]  # west, south, east, north
CITY_BOXES: dict[str, Box] = {
    "Jackson": (-90.35, 32.20, -90.05, 32.45),
    "New York": (-74.05, 40.68, -73.90, 40.88),
    "Los Angeles": (-118.5, 33.9, -118.1, 34.2),
    "Chicago": (-87.8, 41.7, -87.5, 42.0),
}
MAX_SHARE = 0.15


def touched_share(parquet: Path, box: Box) -> float:
    """The share of the file in row groups a query for `box` has to read."""
    w, s, e, n = box
    stat = "max(TRY_CAST(stats_{}_value AS DOUBLE)) FILTER (path_in_schema = 'bbox, {}')"
    return (
        connect()
        .execute(f"""
        WITH g AS (SELECT sum(total_compressed_size) AS size,
            {stat.format("min", "xmin")} AS x0, {stat.format("max", "xmax")} AS x1,
            {stat.format("min", "ymin")} AS y0, {stat.format("max", "ymax")} AS y1
            FROM parquet_metadata({quote(parquet)}) GROUP BY row_group_id)
        SELECT coalesce(sum(size) FILTER (x0 <= {e} AND x1 >= {w} AND y0 <= {n} AND y1 >= {s}), 0) / sum(size)
        FROM g""")
        .fetchone()[0]
    )


def check(dataset: Dataset, zips: list[Path], parquet: Path) -> list[str]:
    con = connect()
    source_view(con, zips)
    con.execute(f"CREATE VIEW built AS FROM {quote(parquet)}")

    def columns(view: str) -> list[tuple[str, str]]:
        return [(r[0], r[1]) for r in con.execute(f"DESCRIBE {view}").fetchall()]

    problems = []
    want, have = columns("source"), [c for c in columns("built") if c[0] != "bbox"]
    if want != have:
        problems.append(f"columns differ from the source: {sorted(set(want) ^ set(have))}")
    if dataset.id not in dict(have):
        return [*problems, f"no id column {dataset.id}"]
    rows, ids, shapes = con.execute(f"""SELECT count(*), count(DISTINCT "{dataset.id}"),
        count(*) FILTER (ST_IsValid(geometry) AND NOT ST_IsEmpty(geometry)) FROM built""").fetchone()
    expected = sum(dbf_rows(z) for z in zips)
    if rows != expected or not rows:
        problems.append(f"{rows:,} rows, the source files have {expected:,}")
    if ids != rows:
        problems.append(f"{dataset.id} is not unique: {ids:,} values in {rows:,} rows")
    if shapes != rows:
        problems.append(f"{rows - shapes:,} rows with a missing or invalid geometry")
    if rows > 50_000:  # in a smaller file a few row groups are always a large share
        for city, box in CITY_BOXES.items():
            if (share := touched_share(parquet, box)) > MAX_SHARE:
                problems.append(f"a {city} query reads {share:.0%} of the file, the limit is {MAX_SHARE:.0%}")
    return problems
