import http.server
import threading
import zipfile
from pathlib import Path

import duckdb
import pytest

XML = """<?xml version="1.0"?><c xmlns:gfc="http://www.isotc211.org/2005/gfc" xmlns:gco="http://www.isotc211.org/2005/gco">
{}</c>"""
ATTR = """<gfc:FC_FeatureAttribute><gfc:memberName><gco:LocalName>{}</gco:LocalName></gfc:memberName>
<gfc:definition><gco:CharacterString>{}</gco:CharacterString></gfc:definition></gfc:FC_FeatureAttribute>"""
DEFINITIONS = {
    "STATEFP": "Current state FIPS code",
    "GEOID": "Census tract identifier",
    "ALAND": "Current land area",
}


def box(x, y, size=0.1):
    return f"POLYGON(({x} {y},{x + size} {y},{x + size} {y + size},{x} {y + size},{x} {y}))"


def write_zip(folder: Path, name: str, rows: list[tuple[str, str, int, str]]) -> Path:
    """A TIGER-like zip: STATEFP, GEOID, ALAND and a polygon, with the Census definitions XML beside it."""
    work = folder / f"src_{name}"
    work.mkdir(parents=True)
    con = duckdb.connect()
    con.execute(
        "INSTALL spatial; LOAD spatial; CREATE TABLE t(STATEFP VARCHAR, GEOID VARCHAR, ALAND BIGINT, wkt VARCHAR)"
    )
    con.executemany("INSERT INTO t VALUES (?, ?, ?, ?)", rows)
    con.execute(f"""COPY (SELECT STATEFP, GEOID, ALAND, ST_GeomFromText(wkt) AS geom FROM t)
        TO '{work / name}.shp' (FORMAT gdal, DRIVER 'ESRI Shapefile', SRS 'EPSG:4269')""")
    (work / f"{name}.shp.ea.iso.xml").write_text(
        XML.format("".join(ATTR.format(*d) for d in DEFINITIONS.items()))
    )
    out = folder / f"{name}.zip"
    with zipfile.ZipFile(out, "w") as z:
        for f in sorted(work.iterdir()):
            z.write(f, f.name)
    return out


@pytest.fixture
def two_state_zips(tmp_path):
    return [
        write_zip(
            tmp_path, "tl_2026_01_tract", [("01", "01001", 5, box(-86, 32)), ("01", "01002", 6, box(-87, 33))]
        ),
        write_zip(tmp_path, "tl_2026_28_tract", [("28", "28001", 7, box(-90, 32))]),
    ]


@pytest.fixture
def aleutian_zip(tmp_path):
    two_sides = "MULTIPOLYGON(((179.2 51.2,179.8 51.2,179.8 51.8,179.2 51.8,179.2 51.2)),((-179.8 51.2,-179.2 51.2,-179.2 51.8,-179.8 51.8,-179.8 51.2)))"
    return write_zip(tmp_path, "tl_2026_02_tract", [("02", "02016", 1, two_sides)])


@pytest.fixture
def serve(tmp_path):
    root = tmp_path / "www"
    root.mkdir()

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a):
            super().__init__(*a, directory=str(root))

        def log_message(self, *a):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def add(name: str, body: bytes) -> str:
        (root / name).write_bytes(body)
        return f"http://127.0.0.1:{server.server_port}/{name}"

    yield add
    server.shutdown()
