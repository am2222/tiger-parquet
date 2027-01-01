import re
from pathlib import Path

from tiger_parquet.registry import LAYERS

ROOT = Path(__file__).parent.parent
CARD = (ROOT / "huggingface/README.md").read_text()


def test_it_says_it_is_not_official():
    assert "not an official U.S. Census Bureau product" in CARD


def test_the_viewer_shows_every_layer():
    assert re.findall(r"data_files: (\w+)/\*\*/\*\.parquet", CARD) == list(LAYERS)


def test_it_fits_every_year():
    assert "TIGER{year}" in CARD and not re.search(r"TIGER/?(Line )?20\d\d|tl_20\d\d", CARD)


def test_the_table_lists_every_layer():
    assert re.findall(r"^\| `(\w+)` \|", CARD, re.MULTILINE) == list(LAYERS)
