import pytest

from tiger_parquet.registry import LAYERS, STATES, layer, release


def test_every_layer_of_2026_is_here():
    assert len(LAYERS) == 49 and len(STATES) == 56
    assert {"COUNTY", "EDGES", "FACES", "ROADS", "ADDR", "TABBLOCK20", "MIL"} <= set(LAYERS)


def test_paths_follow_the_census_folders():
    assert release(2027) == "TIGER2027"
    assert LAYERS["TRACT"].metadata_key == "metadata/TRACT.json"


def test_mistakes_are_caught_when_the_layer_is_defined():
    with pytest.raises(ValueError, match="already"):
        layer("TRACT", "X", "X.", "GEOID")
    with pytest.raises(ValueError, match="key"):
        layer("NEW", "X", "X.")
    assert "NEW" not in LAYERS
