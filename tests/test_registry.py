import pytest

from tiger_parquet.registry import DATASETS, dataset
from tiger_parquet.sources import STATE_FIPS, Files, Tiger


def test_the_pilot_datasets():
    assert list(DATASETS) == ["state", "county", "tract", "block_group", "place", "zcta"]
    assert len(STATE_FIPS) == 56 and {"01", "11", "72"} <= STATE_FIPS


def test_keys():
    tract = DATASETS["tract"]
    assert tract.data_key(2026) == "tiger/geoparquet/year=2026/layer=tract/tract.parquet"
    assert tract.metadata_key(2026) == "metadata/tiger/year=2026/tract.json"


def test_a_dataset_is_one_function():
    registry = {}

    @dataset(title="Counties", id="GEOID", registry=registry)
    def county(tiger: Tiger):
        """Counties and equivalent areas."""
        return tiger.national("COUNTY")

    made = registry["county"]
    assert made.description == "Counties and equivalent areas."
    assert made.files(2025) == Files(
        "https://www2.census.gov/geo/tiger/TIGER2025/COUNTY/", ("tl_2025_us_county.zip",)
    )
    assert made.source is Tiger


def test_by_state_asks_for_every_state():
    files = Tiger(2026).by_state("BG")
    assert len(files.names) == 56 and files.names[0] == "tl_2026_01_bg.zip"


def test_mistakes_are_caught_when_the_dataset_is_defined():
    with pytest.raises(TypeError, match="source"):

        @dataset(title="X", id="GEOID", registry={})
        def no_annotation(tiger):
            """X."""

    with pytest.raises(TypeError, match="docstring"):

        @dataset(title="X", id="GEOID", registry={})
        def no_docstring(tiger: Tiger):
            return tiger.national("X")

    registry = {}
    for expected in (None, ValueError):

        def twice(tiger: Tiger):
            """X."""

        if expected is None:
            dataset(title="X", id="GEOID", registry=registry)(twice)
        else:
            with pytest.raises(expected, match="twice"):
                dataset(title="X", id="GEOID", registry=registry)(twice)
