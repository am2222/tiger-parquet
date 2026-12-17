import duckdb
import pytest

from tiger_parquet.cli import main


@pytest.mark.live
def test_states_from_census(tmp_path):
    assert main(["build", "state", "--year", "2026", "--out", str(tmp_path)]) == 0
    assert duckdb.sql(f"SELECT count(*) FROM '{tmp_path}/state.parquet'").fetchone() == (56,)
