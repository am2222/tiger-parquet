from pathlib import Path

import pytest

from tiger_parquet.registry import DATASETS
from tiger_parquet.sources import (
    SourceError,
    SourceFile,
    column_definitions,
    dbf_rows,
    download,
    parse_listing,
)

FILES = DATASETS["tract"].files(2026)
LISTING = (Path(__file__).parent / "fixtures/tract_listing.html").read_text()


def test_parse_listing():
    found = parse_listing(LISTING, FILES)
    assert len(found) == 56 and found[0].name == "tl_2026_01_tract.zip"
    assert found[0].url == "https://www2.census.gov/geo/tiger/TIGER2026/TRACT/tl_2026_01_tract.zip"
    assert found[0].modified.startswith("2026-")


def test_a_missing_state_stops_the_build():
    with pytest.raises(SourceError, match="tl_2026_28_tract.zip"):
        parse_listing(LISTING.replace("tl_2026_28_tract.zip", "x"), FILES)


def test_a_web_page_instead_of_a_zip_stops_the_build(tmp_path, serve):
    url = serve("tl_2026_28_tract.zip", b"<html>blocked</html>")
    with pytest.raises(SourceError, match="tl_2026_28_tract.zip"):
        download([SourceFile("tl_2026_28_tract.zip", url, "")], tmp_path / "out", wait=0)


def test_download(tmp_path, serve, two_state_zips):
    files = [SourceFile(z.name, serve(z.name, z.read_bytes()), "") for z in two_state_zips]
    got = download(files, tmp_path / "out", wait=0)
    assert [p.name for p in got] == [z.name for z in two_state_zips]
    assert got[0].read_bytes() == two_state_zips[0].read_bytes()


def test_dbf_rows_and_definitions(two_state_zips):
    assert [dbf_rows(z) for z in two_state_zips] == [2, 1]
    assert column_definitions(two_state_zips[0])["GEOID"] == "Census tract identifier"
