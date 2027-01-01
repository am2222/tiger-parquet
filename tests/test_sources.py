from dataclasses import replace
from pathlib import Path

import pytest

from tiger_parquet import sources
from tiger_parquet.registry import LAYERS
from tiger_parquet.sources import (
    ROOT,
    SourceError,
    SourceFile,
    column_definitions,
    dbf_rows,
    download,
    parse_listing,
    parts,
)

URL = "https://www2.census.gov/geo/tiger/TIGER2026/TRACT/"
LISTING = (Path(__file__).parent / "fixtures/tract_listing.html").read_text()
TRACT, ROADS = LAYERS["TRACT"], replace(LAYERS["ROADS"], states={"01", "28"})


def files(*names):
    return [SourceFile(n, f"https://x/{n}", "2026-10-06 09:00") for n in names]


def test_parse_listing():
    found = parse_listing(LISTING, URL)
    assert len(found) == 56 and found[0].name == "tl_2026_01_tract.zip"
    assert found[0].url == URL + "tl_2026_01_tract.zip" and found[0].modified.startswith("2026-")


@pytest.mark.parametrize("html", ["", "<html></html>", LISTING[: len(LISTING) // 2]])
def test_a_cut_off_listing_stops_the_build(html):
    with pytest.raises(SourceError, match="incomplete"):
        parse_listing(html, URL)


def test_state_and_county_codes_become_partitions():
    got = parts(TRACT, 2026, parse_listing(LISTING, URL))
    assert len(got) == 56 and got[0].key == "TRACT/state=01/tl_2026_01_tract.parquet"
    got = parts(ROADS, 2026, files("tl_2026_01001_roads.zip", "tl_2026_28049_roads.zip"))
    assert [p.key for p in got] == [
        "ROADS/state=01/county=001/tl_2026_01001_roads.parquet",
        "ROADS/state=28/county=049/tl_2026_28049_roads.parquet",
    ]
    (part,) = parts(LAYERS["STATE"], 2026, files("tl_2026_us_state.zip"))
    assert part.key == "STATE/tl_2026_us_state.parquet"


def test_the_suffix_is_the_bureaus():
    (part,) = parts(replace(LAYERS["CD"], states={"01"}), 2027, files("tl_2027_01_cd121.zip"))
    assert part.key == "CD/state=01/tl_2027_01_cd121.parquet"


@pytest.mark.parametrize(
    "names,word",
    [
        (["tl_2026_01001_roads.zip"], "28"),  # a state is missing
        (["tl_2026_01001_roads.zip", "tl_2026_28049_roads.zip", "tl_2026_99001_roads.zip"], "99"),
        (["tl_2026_01001_roads.zip", "tl_2026_28049_roads.zip", "readme.zip"], "readme"),
        (["tl_2026_01001_roads.zip", "tl_2026_28049_rails.zip"], "belong"),
        (["tl_2026_01001_roads.zip", "tl_2026_28_roads.zip"], "belong"),
        (["tl_2025_01001_roads.zip"], "unexpected"),
    ],
)
def test_anything_unexpected_stops_the_build(names, word):
    with pytest.raises(SourceError, match=word):
        parts(ROADS, 2026, files(*names))


def test_a_web_page_instead_of_a_zip_stops_the_build(tmp_path, serve):
    url = serve("tl_2026_28_tract.zip", b"<html>blocked</html>")
    with pytest.raises(SourceError, match="tl_2026_28_tract.zip"):
        download(SourceFile("tl_2026_28_tract.zip", url, ""), tmp_path, wait=0)


def test_download(tmp_path, serve, tract_zip):
    got = download(
        SourceFile(tract_zip.name, serve(tract_zip.name, tract_zip.read_bytes()), ""), tmp_path / "www"
    )
    assert got.name == tract_zip.name and got.read_bytes() == tract_zip.read_bytes()


def test_a_file_the_website_refuses_comes_from_ftp(tmp_path, monkeypatch, tract_zip):
    asked = []

    def get(url, tries, wait):
        asked.append(url)
        return tract_zip.read_bytes() if url.startswith("ftp://") else b"<html>Request Rejected</html>"

    monkeypatch.setattr(sources, "_get", get)
    got = download(SourceFile("x.zip", ROOT + "TIGER2026/ROADS/x.zip", ""), tmp_path, wait=0)
    assert got.read_bytes() == tract_zip.read_bytes()
    assert asked[-1] == "ftp://ftp2.census.gov/geo/tiger/TIGER2026/ROADS/x.zip" and len(asked) == 3


def test_dbf_rows_and_definitions(tract_zip):
    assert dbf_rows(tract_zip) == 2
    assert column_definitions(tract_zip)["GEOID"] == "Census tract identifier"
