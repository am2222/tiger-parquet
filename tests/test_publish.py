import subprocess
from dataclasses import replace

import pytest

from tiger_parquet import cli
from tiger_parquet.convert import build
from tiger_parquet.publish import describe, is_current, publish
from tiger_parquet.registry import DATASETS
from tiger_parquet.sources import SourceFile

TRACT = DATASETS["tract"]
F1 = SourceFile("tl_2026_01_tract.zip", "https://x/tl_2026_01_tract.zip", "2026-10-06 09:00")


class FakeRun:
    def __init__(self, fail_on=None):
        self.keys, self.fail_on = [], fail_on

    def __call__(self, args, check=True, **kw):
        key = args[4].removeprefix("s3://b/")
        self.keys.append(key)
        if key == self.fail_on:
            raise subprocess.CalledProcessError(1, args)


@pytest.fixture
def built(tmp_path, two_state_zips):
    out = tmp_path / "tract.parquet"
    build(TRACT, two_state_zips, out)
    return out, describe(TRACT, 2026, [F1], two_state_zips, out)


def test_describe(built):
    out, meta = built
    assert meta["rows"] == 3 and meta["bytes"] == out.stat().st_size and len(meta["sha256"]) == 64
    assert meta["columns"][0] == {
        "name": "STATEFP",
        "type": "VARCHAR",
        "description": "Current state FIPS code",
    }
    assert all(c["description"] for c in meta["columns"])
    assert meta["sources"] == [{"name": F1.name, "url": F1.url, "modified": F1.modified}]
    assert meta["example"]["GEOID"] == "01001" and "geometry" not in meta["example"]


def test_a_column_census_does_not_define_is_an_error(built, two_state_zips, tmp_path, monkeypatch):
    monkeypatch.setattr("tiger_parquet.publish.column_definitions", lambda z: {"GEOID": "x", "ALAND": "y"})
    with pytest.raises(ValueError, match="STATEFP"):
        describe(TRACT, 2026, [F1], two_state_zips, built[0])


def test_is_current(built):
    _, meta = built
    assert is_current(meta, [F1])
    assert not is_current(None, [F1])
    assert not is_current(meta, [replace(F1, modified="2026-11-09 10:00")])


def test_metadata_goes_last_and_never_after_a_failed_upload(built):
    out, meta = built
    run = FakeRun()
    publish("b", TRACT, 2026, out, meta, run=run)
    assert run.keys == [TRACT.data_key(2026), TRACT.metadata_key(2026)]
    run = FakeRun(fail_on=TRACT.data_key(2026))
    with pytest.raises(subprocess.CalledProcessError):
        publish("b", TRACT, 2026, out, meta, run=run)
    assert run.keys == [TRACT.data_key(2026)]


def test_a_failed_check_uploads_nothing(monkeypatch, two_state_zips, tmp_path):
    uploads = []
    monkeypatch.setattr(cli, "list_files", lambda files: [F1])
    monkeypatch.setattr(cli, "download", lambda files, dest: two_state_zips)
    monkeypatch.setattr(cli, "check", lambda *a: ["2 rows, Census has 3"])
    monkeypatch.setattr(cli, "published", lambda *a: None)
    monkeypatch.setattr(cli, "publish", lambda *a, **k: uploads.append(a))
    args = ["publish", "tract", "--year", "2026", "--bucket", "b", "--out", str(tmp_path / "o")]
    assert cli.main(args) == 1
    assert uploads == []


def test_the_next_run_skips_what_is_published_and_builds_what_failed(monkeypatch, tmp_path):
    done = {"sources": [{"name": F1.name, "url": F1.url, "modified": F1.modified}]}
    built = []
    monkeypatch.setattr(cli, "list_files", lambda files: [F1])
    monkeypatch.setattr(
        cli, "published", lambda bucket, dataset, year: done if dataset.name == "state" else None
    )
    monkeypatch.setattr(cli, "make", lambda dataset, *a: built.append(dataset.name) or (tmp_path, {}))
    monkeypatch.setattr(cli, "publish", lambda *a: None)
    for name in ("state", "tract"):
        assert cli.main(["publish", name, "--year", "2026", "--bucket", "b"]) == 0
    assert built == ["tract"]
    assert cli.main(["publish", "state", "--year", "2026", "--bucket", "b", "--force"]) == 0
    assert built == ["tract", "state"]
