import json

import duckdb
import pytest

from tiger_parquet.database import build_database


@pytest.fixture
def published(tmp_path):
    """A national, a state and a county layer, as in a dataset."""
    layers = {
        "STATE": {"us": "STATE/tl_2026_us_state.parquet"},
        "TRACT": {a: f"TRACT/state={a}/tl_2026_{a}_tract.parquet" for a in ("01", "28")},
        "ROADS": {
            a: f"ROADS/state={a[:2]}/county={a[2:]}/tl_2026_{a}_roads.parquet"
            for a in ("01001", "28001", "28049")
        },
    }
    (tmp_path / "metadata").mkdir()
    for layer, files in layers.items():
        for area, path in files.items():
            (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
            duckdb.sql(f"COPY (SELECT '{area}' AS id) TO '{tmp_path / path}' (FORMAT parquet)")
        meta = {
            "layer": layer,
            "year": 2026,
            "title": "It's a title",
            "description": "X.",
            "files": [{"area": a, "path": p} for a, p in files.items()],
        }
        (tmp_path / f"metadata/{layer}.json").write_text(json.dumps(meta))
    return tmp_path


def attach(folder):
    con = duckdb.connect()
    con.execute(f"ATTACH '{folder / 'tiger.ddb'}' AS tiger (READ_ONLY)")
    return con


def test_each_layer_is_a_view(published):
    assert build_database(published / "metadata", str(published), published / "tiger.ddb") == 3
    con = attach(published)
    assert con.execute("FROM tiger.state").fetchall() == [("us",)]
    assert con.execute("FROM tiger.tract WHERE state = '01'").fetchall() == [("01", "01")]
    assert con.execute("SELECT id, state, county FROM tiger.roads WHERE county = '049'").fetchall() == [
        ("28049", "28", "049")
    ]
    assert con.execute("SELECT count(*) FROM tiger.roads").fetchone() == (3,)


def test_a_filter_on_the_codes_opens_only_those_files(published):
    build_database(published / "metadata", str(published), published / "tiger.ddb")
    for path in published.glob("ROADS/state=28/*/*.parquet"):
        path.write_bytes(b"not a Parquet file")
    assert attach(published).execute("SELECT id FROM tiger.roads WHERE state = '01'").fetchall() == [
        ("01001",)
    ]


def test_an_unexpected_file_name_stops_it(published):
    path = published / "metadata/TRACT.json"
    path.write_text(path.read_text().replace("tl_2026_28_tract", "tl_2026_28_tract2"))
    with pytest.raises(ValueError, match="TRACT"):
        build_database(published / "metadata", str(published), published / "tiger.ddb")
