import json

import duckdb
import pytest
from conftest import box, write_zip

from tiger_parquet.check import CITY_BOXES, check, touched_share
from tiger_parquet.convert import build
from tiger_parquet.registry import DATASETS

TRACT = DATASETS["tract"]


@pytest.fixture
def con():
    c = duckdb.connect()
    c.execute("INSTALL spatial; LOAD spatial")
    return c


@pytest.fixture
def out(tmp_path):
    return tmp_path / "tract.parquet"


def test_keeps_census_columns(con, two_state_zips, out):
    build(TRACT, two_state_zips, out)
    cols = {r[0]: r[1] for r in con.execute(f"DESCRIBE FROM '{out}'").fetchall()}
    assert list(cols) == ["STATEFP", "GEOID", "ALAND", "geometry", "bbox"]
    assert cols["STATEFP"] == "VARCHAR" and cols["geometry"] == "GEOMETRY('EPSG:4269')"
    assert con.execute(f"SELECT min(STATEFP), count(*) FROM '{out}'").fetchone() == ("01", 3)


def test_metadata_declares_the_bbox_column(con, two_state_zips, out):
    build(TRACT, two_state_zips, out)
    rows = con.execute(
        f"SELECT decode(value) FROM parquet_kv_metadata('{out}') WHERE decode(key) = 'geo'"
    ).fetchall()
    assert len(rows) == 1
    geo = json.loads(rows[0][0])
    assert geo["version"] == "1.1.0" and geo["primary_column"] == "geometry"
    column = geo["columns"]["geometry"]
    assert column["covering"]["bbox"]["xmin"] == ["bbox", "xmin"] and column["crs"]["id"]["code"] == 4269


def test_a_feature_across_the_antimeridian_is_found_from_both_sides(con, aleutian_zip, out):
    build(TRACT, [aleutian_zip], out)
    for w, e in ((179.0, 179.9), (-179.9, -179.0)):
        n = con.execute(f"""SELECT count(*) FROM '{out}' WHERE bbox.xmin <= {e} AND bbox.xmax >= {w}
            AND bbox.ymin <= 52 AND bbox.ymax >= 51""").fetchone()[0]
        assert n == 1


def test_a_good_file_passes(two_state_zips, out):
    build(TRACT, two_state_zips, out)
    assert check(TRACT, two_state_zips, out) == []


@pytest.mark.parametrize(
    "query,word",
    [
        ("SELECT * FROM t LIMIT 2", "rows"),
        ("SELECT * REPLACE ('01001' AS GEOID) FROM t", "unique"),
        (
            "SELECT * REPLACE (CASE WHEN GEOID = '01001' THEN NULL ELSE geometry END AS geometry) FROM t",
            "geometry",
        ),
        ("SELECT * EXCLUDE (ALAND) FROM t", "columns"),
    ],
)
def test_damage_is_reported(con, query, word, two_state_zips, out, tmp_path):
    build(TRACT, two_state_zips, out)
    bad = tmp_path / "bad.parquet"
    con.execute(f"CREATE VIEW t AS FROM '{out}'")
    con.execute(f"COPY ({query}) TO '{bad}' (FORMAT parquet)")
    assert any(word in p for p in check(TRACT, two_state_zips, bad))


def test_touched_share(two_state_zips, out):
    build(TRACT, two_state_zips, out)
    assert touched_share(out, (-90.35, 32.0, -90.0, 32.5)) == 1.0
    assert touched_share(out, (10, 10, 11, 11)) == 0.0
    assert set(CITY_BOXES) == {"Jackson", "New York", "Los Angeles", "Chicago"}


def test_touched_share_with_ids_that_are_not_numbers(tmp_path, out):
    """GEOIDFQ values look like 1400000US04012020102; their statistics must not be read as coordinates."""
    z = write_zip(tmp_path, "tl_2026_04_tract", [("04", "1400000US04012020102", 1, box(-112, 33))])
    build(TRACT, [z], out)
    assert touched_share(out, (-112.5, 32.5, -111.5, 33.5)) == 1.0
