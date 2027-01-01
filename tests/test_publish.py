import json
from dataclasses import replace
from types import SimpleNamespace

import pytest
from huggingface_hub.errors import HfHubHTTPError, RemoteEntryNotFoundError

from tiger_parquet import cli, publish
from tiger_parquet.convert import build
from tiger_parquet.publish import describe_file, describe_layer, is_current, merge, published, upload
from tiger_parquet.registry import LAYERS
from tiger_parquet.sources import Part, SourceError, SourceFile

TRACT, ROADS = LAYERS["TRACT"], LAYERS["ROADS"]
F1 = SourceFile("tl_2026_01_tract.zip", "https://x/tl_2026_01_tract.zip", "2026-10-06 09:00")
PART = Part("01", "TRACT/state=01/tl_2026_01_tract.parquet", F1)


def failure(kind, status):
    return kind("no", response=SimpleNamespace(status_code=status, headers={}, request=None))


class FakeHub:
    """A dataset repository in memory."""

    def __init__(self, errors=()):
        self.files, self.commits, self.errors, self.repos = {}, [], list(errors), set()

    def hf_hub_download(self, repo, key, repo_type, local_dir):
        if key not in self.files:
            raise failure(RemoteEntryNotFoundError, 404)
        path = local_dir + "/x.json"
        with open(path, "wb") as f:
            f.write(self.files[key])
        return path

    def create_commit(self, repo, operations, commit_message, repo_type):
        if self.errors:
            raise failure(HfHubHTTPError, self.errors.pop())
        self.repos.add(repo)
        self.commits.append([o.path_in_repo for o in operations])
        for o in operations:
            with o.as_file() as f:
                self.files[o.path_in_repo] = f.read()


@pytest.fixture
def built(tmp_path, tract_zip):
    out = tmp_path / "tract.parquet"
    build(TRACT, tract_zip, out)
    return out, describe_layer(TRACT, 2026, tract_zip, out, 1), describe_file(PART, out)


def test_describe(built):
    out, shared, file = built
    assert file["rows"] == 2 and file["bytes"] == out.stat().st_size and len(file["sha256"]) == 64
    assert shared["columns"][0] == {
        "name": "STATEFP",
        "type": "VARCHAR",
        "description": "Current state FIPS code",
    }
    assert all(c["description"] for c in shared["columns"])
    assert shared["example"]["GEOID"] == "01001" and "geometry" not in shared["example"]


def test_a_column_census_does_not_define_is_an_error(built, tract_zip, monkeypatch):
    monkeypatch.setattr(publish, "column_definitions", lambda z: {"GEOID": "x", "ALAND": "y"})
    with pytest.raises(ValueError, match="STATEFP"):
        describe_layer(TRACT, 2026, tract_zip, built[0], 1)


def test_is_current(built):
    meta = {"files": [built[2]]}
    assert is_current(meta, PART)
    assert not is_current(None, PART)
    assert not is_current(meta, replace(PART, source=replace(F1, modified="2026-11-09 10:00")))


def test_merge_keeps_the_other_files_and_drops_what_census_dropped():
    a, b, gone = ({"path": p, "v": 1} for p in ("a", "b", "gone"))
    got = merge(
        {"files": [a, b, gone]},
        {"layer": "X"},
        [{"path": "b", "v": 2}],
        [Part("1", "a", F1), Part("2", "b", F1)],
    )
    assert got == {"layer": "X", "files": [a, {"path": "b", "v": 2}]}


def test_data_and_metadata_go_in_one_commit(built):
    hub = FakeHub()
    meta = merge(None, built[1], [built[2]], [PART])
    upload(hub, "o/r", TRACT, meta, {PART.key: built[0]})
    assert hub.commits == [[PART.key, "metadata/TRACT.json"]]
    assert published(hub, "o/r", TRACT) == meta
    assert published(hub, "o/r", ROADS) is None


def test_a_commit_at_the_same_moment_is_tried_again_and_other_errors_are_not(built):
    hub = FakeHub(errors=[412, 409])
    upload(hub, "o/r", TRACT, {}, {PART.key: built[0]}, wait=0)
    assert len(hub.commits) == 1
    with pytest.raises(HfHubHTTPError):
        upload(FakeHub(errors=[403]), "o/r", TRACT, {}, {PART.key: built[0]}, wait=0)


@pytest.fixture
def three_states(monkeypatch, tmp_path):
    """A layer of three state files and a hub, with the building replaced."""
    hub, state = FakeHub(), SimpleNamespace(built=[], broken=set(), modified="1")

    def list_parts(layer, year):
        return [
            Part(s, f"p/{s}.parquet", SourceFile(f"{s}.zip", "", state.modified)) for s in ("01", "02", "04")
        ]

    def make(layer, year, part, expected, out):
        if part.area in state.broken:
            raise SourceError("down")
        state.built.append(part.area)
        path = tmp_path / f"{part.area}.parquet"
        path.write_bytes(b"x")
        file = {"path": part.key, "modified": part.source.modified}
        return path, {"layer": layer.name}, file

    monkeypatch.setattr(cli, "HfApi", lambda: hub)
    monkeypatch.setattr(cli, "list_parts", list_parts)
    monkeypatch.setattr(cli, "make", make)
    return hub, state


def go(*extra):
    return cli.main(["publish", "ROADS", "--year", "2026", "--owner", "o", *extra])


def test_a_failed_state_does_not_stop_the_others_and_is_tried_again(three_states):
    hub, state = three_states
    state.broken = {"02"}
    assert go() == 1
    assert sorted(state.built) == ["01", "04"] and len(hub.commits) == 1 and hub.repos == {"o/TIGER2026"}
    state.broken = set()
    assert go() == 0
    assert state.built[2:] == ["02"]
    meta = json.loads(hub.files["metadata/ROADS.json"])
    assert [f["path"] for f in meta["files"]] == ["p/01.parquet", "p/02.parquet", "p/04.parquet"]
    assert go() == 0 and len(state.built) == 3  # nothing changed, nothing built
    assert go("--state", "02", "--force") == 0 and state.built[3:] == ["02"]
    state.modified = "2"
    assert go() == 0 and sorted(state.built[4:]) == ["01", "02", "04"]


def test_large_layers_are_committed_in_batches(three_states, monkeypatch):
    hub, _ = three_states
    monkeypatch.setattr(cli, "BATCH_FILES", 2)
    assert go() == 0
    assert [len(c) for c in hub.commits] == [3, 2]


def test_a_failed_check_uploads_nothing(monkeypatch, tract_zip, tmp_path):
    hub = FakeHub()
    monkeypatch.setattr(cli, "HfApi", lambda: hub)
    monkeypatch.setattr(cli, "list_parts", lambda *a: [PART])
    monkeypatch.setattr(cli, "download", lambda *a: tract_zip)
    monkeypatch.setattr(cli, "check", lambda *a: ["2 rows, Census has 3"])
    assert cli.main(["publish", "TRACT", "--year", "2026", "--owner", "o", "--out", str(tmp_path / "o")]) == 1
    assert hub.commits == []


def test_coverage_fails_when_census_adds_or_drops_a_layer(monkeypatch, capsys):
    monkeypatch.setattr(cli, "list_folders", lambda year: set(LAYERS))
    assert cli.main(["coverage", "--year", "2027"]) == 0
    monkeypatch.setattr(cli, "list_folders", lambda year: set(LAYERS) - {"CD"} | {"NEWLAYER"})
    assert cli.main(["coverage", "--year", "2027"]) == 1
    err = capsys.readouterr().err
    assert "NEWLAYER" in err and "CD" in err


def test_folders_are_not_mistaken_for_columns(monkeypatch, tract_zip, tmp_path):
    """DuckDB reads state=01 in a path as a column; it must not end up in the checks or the metadata."""
    hub, source = FakeHub(), tract_zip.read_bytes()

    def download(file, folder):
        (folder / file.name).write_bytes(source)
        return folder / file.name

    monkeypatch.setattr(cli, "HfApi", lambda: hub)
    monkeypatch.setattr(cli, "list_parts", lambda *a: [PART])
    monkeypatch.setattr(cli, "download", download)
    assert cli.main(["publish", "TRACT", "--year", "2026", "--owner", "o", "--out", str(tmp_path / "o")]) == 0
    meta = json.loads(hub.files["metadata/TRACT.json"])
    assert [c["name"] for c in meta["columns"]] == ["STATEFP", "GEOID", "ALAND", "geometry", "bbox"]
    assert "state" not in meta["example"] and meta["files"][0]["rows"] == 2
