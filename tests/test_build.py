import json
import zipfile
from dataclasses import replace

import duckdb
import pytest
from conftest import box, write_zip

from tiger_parquet.check import check
from tiger_parquet.convert import build
from tiger_parquet.registry import LAYERS
from tiger_parquet.sources import partition

TRACT, ROADS, FACESAL = LAYERS["TRACT"], LAYERS["ROADS"], LAYERS["FACESAL"]


@pytest.fixture
def con():
    c = duckdb.connect()
    c.execute("INSTALL spatial; LOAD spatial")
    return c


@pytest.fixture
def out(tmp_path):
    return tmp_path / "tract.parquet"


def test_keeps_census_columns(con, tract_zip, out):
    build(TRACT, tract_zip, out)
    cols = {r[0]: r[1] for r in con.execute(f"DESCRIBE FROM '{out}'").fetchall()}
    assert list(cols) == ["STATEFP", "GEOID", "ALAND", "geometry", "bbox"]
    assert cols["STATEFP"] == "VARCHAR" and cols["geometry"] == "GEOMETRY('EPSG:4269')"
    assert con.execute(f"SELECT min(STATEFP), count(*) FROM '{out}'").fetchone() == ("01", 2)


def test_metadata_declares_the_bbox_column(con, tract_zip, out):
    build(TRACT, tract_zip, out)
    rows = con.execute(
        f"SELECT decode(value) FROM parquet_kv_metadata('{out}') WHERE decode(key) = 'geo'"
    ).fetchall()
    assert len(rows) == 1
    geo = json.loads(rows[0][0])
    assert geo["version"] == "1.1.0" and geo["primary_column"] == "geometry"
    column = geo["columns"]["geometry"]
    assert column["covering"]["bbox"]["xmin"] == ["bbox", "xmin"] and column["crs"]["id"]["code"] == 4269


def test_a_feature_across_the_antimeridian_is_found_from_both_sides(con, aleutian_zip, out):
    build(TRACT, aleutian_zip, out)
    for w, e in ((179.0, 179.9), (-179.9, -179.0)):
        n = con.execute(f"""SELECT count(*) FROM '{out}' WHERE bbox.xmin <= {e} AND bbox.xmax >= {w}
            AND bbox.ymin <= 52 AND bbox.ymax >= 51""").fetchone()[0]
        assert n == 1


def test_a_good_file_passes(tract_zip, out):
    build(TRACT, tract_zip, out)
    assert check(TRACT, tract_zip, out) == []


@pytest.mark.parametrize(
    "query,word",
    [
        ("SELECT * FROM t LIMIT 1", "rows"),
        ("SELECT * REPLACE ('01001' AS GEOID) FROM t", "values"),
        (
            "SELECT * REPLACE (CASE WHEN GEOID = '01001' THEN NULL ELSE geometry END AS geometry) FROM t",
            "shapes",
        ),
        ("SELECT * EXCLUDE (ALAND) FROM t", "columns"),
    ],
)
def test_damage_is_reported(con, query, word, tract_zip, out, tmp_path):
    build(TRACT, tract_zip, out)
    bad = tmp_path / "bad.parquet"
    con.execute(f"CREATE VIEW t AS FROM '{out}'")
    con.execute(f"COPY ({query}) TO '{bad}' (FORMAT parquet)")
    assert any(word in p for p in check(TRACT, tract_zip, bad))


def test_partitions_say_which_county_a_row_is_from(con, tmp_path):
    """The same road can be in two counties' files. Both stay, and the path tells them apart."""
    layer = replace(ROADS, key=("GEOID",))
    for code in ("01001", "28049"):
        z = write_zip(tmp_path, f"tl_2026_{code}_roads", [(code[:2], "110", 1, box(-90, 32))])
        build(layer, z, tmp_path / f"r/{partition(code)}{z.stem}.parquet")
    query = f"SELECT state, county FROM read_parquet('{tmp_path}/r/**/*.parquet', hive_types_autocast=false)"
    assert con.execute(f"{query} ORDER BY 1").fetchall() == [("01", "001"), ("28", "049")]
    assert con.execute(f"{query} WHERE state = '28' AND county = '049'").fetchall() == [("28", "049")]


def test_a_table_without_shapes(con, tmp_path, out):
    z = table_zip(con, tmp_path, "tl_2026_01_facesal", [(5, "a"), (3, "b"), (5, "a")])
    build(FACESAL, z, out)
    assert con.execute(f"SELECT * FROM '{out}'").fetchall() == [(3, "b"), (5, "a"), (5, "a")]
    assert [r[0] for r in con.execute(f"DESCRIBE FROM '{out}'").fetchall()] == ["TFID", "AREAID"]
    assert check(FACESAL, z, out) == []


def table_zip(con, folder, name, rows):
    """A zip with a .dbf and no .shp, as the Census Bureau publishes tables."""
    work = folder / f"dbf_{name}"
    work.mkdir()
    con.execute("CREATE OR REPLACE TABLE d(TFID BIGINT, AREAID VARCHAR, g GEOMETRY)")
    con.executemany("INSERT INTO d VALUES (?, ?, ST_Point(0, 0))", rows)
    con.execute(f"COPY d TO '{work / name}.shp' (FORMAT gdal, DRIVER 'ESRI Shapefile')")
    out = folder / f"{name}.zip"
    with zipfile.ZipFile(out, "w") as z:
        z.write(work / f"{name}.dbf", f"{name}.dbf")
        z.writestr(f"{name}.dbf.xml", "")  # GDAL opens a zip of one file differently
    return out
