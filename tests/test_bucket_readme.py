from pathlib import Path

from tiger_parquet.registry import DATASETS

README = (Path(__file__).parent.parent / "bucket/README.txt").read_text()


def test_it_says_it_is_not_official():
    assert "NOT AN OFFICIAL U.S. CENSUS BUREAU PRODUCT" in README


def test_it_lists_every_dataset():
    layers = next(line for line in README.splitlines() if line.startswith("Layers: "))
    assert layers.removeprefix("Layers: ").split(", ") == list(DATASETS)
