import duckdb
import pytest

from tiger_parquet.cli import main


@pytest.mark.live
def test_states_from_census(tmp_path):
    assert main(["build", "STATE", "--year", "2026", "--out", str(tmp_path)]) == 0
    file = tmp_path / "TIGER2026/STATE/tl_2026_us_state.parquet"
    assert duckdb.sql(f"SELECT count(*) FROM '{file}'").fetchone() == (56,)


@pytest.mark.live
@pytest.mark.parametrize("year", ["2025", "2026"])
def test_every_census_folder_is_covered(year):
    assert main(["coverage", "--year", year]) == 0
