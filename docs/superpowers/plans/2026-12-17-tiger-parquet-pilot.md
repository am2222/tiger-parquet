# tiger-parquet Pilot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish six 2026 TIGER/Line layers as checked, location-sorted GeoParquet from GitHub Actions.

**Architecture:** A small Python package lists and downloads the Census zips for a layer, builds one Parquet file with DuckDB spatial, checks it against the source, and uploads it with the AWS CLI. Actions runs one job per layer.

**Tech Stack:** Python 3.12, uv, duckdb (spatial), pytest, GitHub Actions, AWS CLI, Terraform.

**Spec:** `docs/superpowers/specs/2026-12-17-tiger-parquet-pilot-design.md`

## Global Constraints

- `duckdb==2.1`. No other runtime dependency.
- Geometry column `geometry` in EPSG:4269; `bbox` struct with `xmin, ymin, xmax, ymax`; zstd; `ROW_GROUP_SIZE 2048`.
- Census column names, types and values are unchanged; `OGC_FID` is dropped.
- Keys: `tiger/geoparquet/year=<year>/layer=<layer>/<layer>.parquet` and `metadata/tiger/year=<year>/<layer>.json`.
- Bucket `tiger-parquet-pilot`, region `us-west-2`.
- README, `README.txt` and the dictionary say: "Not an official U.S. Census Bureau product."
- **Never commit or push without the owner asking.** Each task ends by showing the diff.
- **Never run `terraform plan`, `apply` or `destroy`.** Hand over the command.

## Review Focus

1. Census answers 200 with an HTML page instead of a zip: the build stops and names the file (Task 2).
2. A state file is missing from the listing: the build stops; no 55-state "national" file (Task 2).
3. The upload dies halfway: the old metadata stays, so the next run rebuilds (Task 4).
4. Alaska crosses the antimeridian, so some `bbox` values span the world: queries may read extra rows but never miss any (Task 3).
5. Codes such as `01` lose their zero: they stay text (Task 3).

## Status and changes (2026-12-17)

Tasks 1 to 4 are built, with the dataset functions and VitePress site the owner asked for. Where the tasks below differ, the code is right:
- `Layer`/`LAYERS` became `Dataset`/`DATASETS` (`registry.py`), filled by `@dataset` functions in `datasets/tiger.py`. `source.py` became `sources.py`.
- Commands take the dataset as an argument: `tiger-parquet build county --year 2026`. `tiger-parquet list` prints the names for the Actions matrix.
- Task 6's dictionary and its test are replaced by generated schema pages; `describe` refuses a column without a definition.
- Task 5 is written, not applied: `tiger-parquet.tf` in `am2222/terraform`, and `ci.yml`, `build.yml` (daily, not weekly) and `docs.yml` here. Its steps 5 and 6 need the bucket.
- Still open: from Task 6, the bucket `README.txt`, the notebook, the registry entry and the application text.

---

### Task 1: Package and layer table

**Files:** Create `pyproject.toml`, `.gitignore`, `LICENSE` (MIT), `src/tiger_parquet/__init__.py`, `src/tiger_parquet/layers.py`, `tests/test_layers.py`

**Interfaces:** Produces `Layer(name: str, directory: str, id_column: str, per_state: bool)` (frozen dataclass), `LAYERS: dict[str, Layer]`, `STATE_FIPS: frozenset[str]` (56 codes: 50 states, DC, 60, 66, 69, 72, 78), `data_key(layer: Layer, year: int) -> str`, `metadata_key(layer: Layer, year: int) -> str`.


| name         | directory | id\_column | per\_state |
| ------------ | --------- | ---------- | ---------- |
| state        | STATE     | GEOID      | no         |
| county       | COUNTY    | GEOID      | no         |
| tract        | TRACT     | GEOID      | yes        |
| block\_group | BG        | GEOID      | yes        |
| place        | PLACE     | GEOID      | yes        |
| zcta         | ZCTA520   | GEOID20    | no         |


- [ ] **Step 1: Failing tests**

```python
def test_layers():
    assert set(LAYERS) == {"state", "county", "tract", "block_group", "place", "zcta"}
    assert len(STATE_FIPS) == 56 and {"01", "11", "72"} <= STATE_FIPS


def test_keys():
    t = LAYERS["tract"]
    assert data_key(t, 2026) == "tiger/geoparquet/year=2026/layer=tract/tract.parquet"
    assert metadata_key(t, 2026) == "metadata/tiger/year=2026/tract.json"
```

- [ ] **Step 2:** `uv run pytest tests/test_layers.py`: FAIL, import error.
- [ ] **Step 3:** Implement. `.gitignore` covers `.venv/`, `build/`, `*.parquet`, `*.zip`, `*.tfstate*`, `.terraform/`.
- [ ] **Step 4:** Same command: PASS. Show the diff.

### Task 2: Source files

**Files:** Create `src/tiger_parquet/source.py`, `tests/test_source.py`, `tests/fixtures/tract_listing.html` (saved from the real directory page)

**Interfaces:** Produces `SourceFile(name: str, url: str, modified: str)`, `SourceError(Exception)`, `parse_listing(html: str, layer: Layer, year: int) -> list[SourceFile]` (sorted, unique), `list_files(layer, year) -> list[SourceFile]`, `download(files: list[SourceFile], dest: Path) -> list[Path]` (4 at a time, 3 tries each), `dbf_rows(zip_path: Path) -> int`.

- [ ] **Step 1: Failing tests**

```python
def test_parse_listing(listing):
    files = parse_listing(listing, LAYERS["tract"], 2026)
    assert len(files) == 56 and files[0].name == "tl_2026_01_tract.zip"
    assert files[0].modified.startswith("2026-")


def test_missing_state_stops(listing):
    with pytest.raises(SourceError, match="28"):
        parse_listing(listing.replace("tl_2026_28_tract.zip", "x"), LAYERS["tract"], 2026)


def test_html_instead_of_zip_stops(tmp_path, serve):  # serve: local http.server fixture
    with pytest.raises(SourceError, match="tl_2026_28_tract.zip"):
        download([serve("tl_2026_28_tract.zip", b"<html>blocked</html>")], tmp_path)


def test_dbf_rows(sample_zip):  # 3 features, written with DuckDB's GDAL COPY
    assert dbf_rows(sample_zip) == 3
```

- [ ] **Step 2:** `uv run pytest tests/test_source.py`: FAIL, import error.
- [ ] **Step 3:** Implement with the standard library. `dbf_rows` reads the little-endian uint32 at byte 4 of the `.dbf` inside the zip. National layers must list exactly one file, `tl_<year>_us_<directory lowercased>.zip`.
- [ ] **Step 4:** Same command: PASS. Show the diff.

### Task 3: Build and check

**Files:** Create `src/tiger_parquet/convert.py`, `src/tiger_parquet/check.py`, `tests/test_convert.py`, `tests/test_check.py`

**Interfaces:**

- Consumes `Layer`, `dbf_rows`.
- Produces `build(layer: Layer, zips: list[Path], out: Path) -> None`, `check(layer: Layer, zips: list[Path], parquet: Path) -> list[str]` (problems; empty means publishable), `touched_share(parquet: Path, bbox: tuple[float, float, float, float]) -> float`, `CITY_BOXES: dict[str, tuple]`.
- `CITY_BOXES`: Jackson (-90.35, 32.20, -90.05, 32.45), New York (-74.05, 40.68, -73.90, 40.88), Los Angeles (-118.5, 33.9, -118.1, 34.2), Chicago (-87.8, 41.7, -87.5, 42.0).

- [ ] **Step 1: Failing tests** (fixtures are small zips written with DuckDB)

```python
def test_build_keeps_census_columns(two_state_zips, out):
    build(TRACT, two_state_zips, out)
    cols = columns(out)
    assert "OGC_FID" not in cols and cols["STATEFP"] == "VARCHAR"
    assert cols["geometry"] == "GEOMETRY('EPSG:4269')" and "bbox" in cols
    assert value(out, "SELECT min(STATEFP) FROM t") == "01"


def test_geo_metadata_declares_bbox_covering(two_state_zips, out):
    build(TRACT, two_state_zips, out)
    assert geo(out)["columns"]["geometry"]["covering"]["bbox"]["xmin"] == ["bbox", "xmin"]


def test_antimeridian_feature_is_found(aleutian_zip, out):
    build(TRACT, [aleutian_zip], out)
    assert rows_in_box(out, (179.0, 51.0, 179.9, 52.0)) == 1
    assert rows_in_box(out, (-179.9, 51.0, -179.0, 52.0)) == 1


def test_good_file_passes(two_state_zips, out):
    build(TRACT, two_state_zips, out)
    assert check(TRACT, two_state_zips, out) == []


@pytest.mark.parametrize(
    "damage,word",
    [
        ("drop_row", "rows"),
        ("duplicate_id", "unique"),
        ("null_geometry", "geometry"),
        ("drop_column", "columns"),
    ],
)
def test_damage_is_reported(damage, word, two_state_zips, damaged):
    assert any(word in p for p in check(TRACT, two_state_zips, damaged(damage)))
```

- [ ] **Step 2:** `uv run pytest tests/test_convert.py tests/test_check.py`: FAIL, import error.
- [ ] **Step 3:** Implement `build`: `ST_Read('/vsizip/<zip>')` per file, `UNION ALL BY NAME`, `ORDER BY ST_Hilbert(geom, {min_x: -180, min_y: -90, max_x: 180, max_y: 90}::BOX_2D)`. If DuckDB does not write the covering itself, write the `geo` key through `KV_METADATA`; the covering test decides.
- [ ] **Step 4:** Implement `check` and `touched_share` (from `parquet_metadata`: compressed bytes of row groups whose `bbox` statistics overlap, divided by the total). The 15% limit applies to `tract` only, and only when the file has more than 50,000 rows.
- [ ] **Step 5:** Same command: PASS. Show the diff.

### Task 4: Publish and command line

**Files:** Create `src/tiger_parquet/publish.py`, `src/tiger_parquet/cli.py`, `tests/test_publish.py`, `tests/test_live.py`; modify `pyproject.toml` (script `tiger-parquet = "tiger_parquet.cli:main"`, pytest marker `live`)

**Interfaces:**

- Produces `metadata(layer, year, files: list[SourceFile], parquet: Path) -> dict` with keys `layer, year, rows, bytes, sha256, columns, built_at, sources` (`sources` is a list of `{name, url, modified}`), `is_current(published: dict | None, files: list[SourceFile]) -> bool`, `publish(bucket: str, layer, year, parquet: Path, meta: dict, run=subprocess.run) -> None`.
- Commands: `tiger-parquet build --layer L --year Y --out DIR`, `tiger-parquet publish --layer L --year Y --bucket B [--force]` (exits 0 with "up to date" when current).

- [ ] **Step 1: Failing tests**

```python
def test_is_current():
    assert is_current({"sources": [as_dict(F1)]}, [F1])
    assert not is_current(None, [F1])
    assert not is_current({"sources": [as_dict(F1)]}, [replace(F1, modified="2026-11-09 10:00")])


def test_metadata_goes_last_and_not_after_a_failed_upload(fake_run, parquet):
    publish("b", TRACT, 2026, parquet, META, run=fake_run)
    assert [c.key for c in fake_run.calls] == [data_key(TRACT, 2026), metadata_key(TRACT, 2026)]
    fake_run.reset(fail_on=data_key(TRACT, 2026))
    with pytest.raises(subprocess.CalledProcessError):
        publish("b", TRACT, 2026, parquet, META, run=fake_run)
    assert len(fake_run.calls) == 1


def test_failed_check_uploads_nothing(cli, fake_run, bad_build):
    assert cli("publish", "--layer", "tract", "--year", "2026", "--bucket", "b") == 1
    assert fake_run.calls == []


@pytest.mark.live
def test_state_layer_for_real(tmp_path):
    assert main(["build", "--layer", "state", "--year", "2026", "--out", str(tmp_path)]) == 0
    assert count(tmp_path / "state.parquet") == 56
```

- [ ] **Step 2:** `uv run pytest -m "not live"`: the new tests FAIL.
- [ ] **Step 3:** Implement, uploading with `aws s3 cp`.
- [ ] **Step 4:** `uv run pytest -m "not live"`, then `uv run pytest -m live`: PASS.
- [ ] **Step 5:** Build all six layers into `build/`. Expected: no check problems, tract has 85,529 rows. Show the diff and the file sizes.

### Task 5: AWS bucket and GitHub Actions

**Files:** Create `tiger-parquet.tf` in a new Orca worktree of `netmapper-terraform`; in this repo create `.github/workflows/ci.yml`, `.github/workflows/build.yml`

**Interfaces:** Terraform outputs `tiger_parquet_role_arn`. The workflow reads repository variables `AWS_ROLE_ARN` and `BUCKET`.

- [ ] **Step 1:** Terraform: a `us-west-2` provider alias; the bucket with public read and list, CORS `GET, HEAD` from `*` exposing `Content-Range, Content-Length, ETag`; a 10 USD monthly budget alert; a role that trusts the existing GitHub OIDC provider for `repo:am2222/tiger-parquet:ref:refs/heads/main` only and may put, get and list in this bucket only.
- [ ] **Step 2:** `terraform fmt` and `terraform validate`: "Success". Give the owner the plan command, and the resource count it should show with nothing changed or destroyed.
- [ ] **Step 3:** `ci.yml`: the offline tests on every push and pull request.
- [ ] **Step 4:** `build.yml`: `workflow_dispatch` (inputs `layer` or `all`, `year`, `force`) and weekly; a matrix of the six layers with `fail-fast: false`, `permissions: id-token: write, contents: read`, and one run at a time per layer.
- [ ] **Step 5:** Once the owner has applied and pushed, run `state` first. This also shows whether Census serves GitHub's machines. Then run `all`.
- [ ] **Step 6:** From a machine without AWS credentials, query Jackson tracts from the public URL. Expected: rows returned, and DuckDB's `EXPLAIN ANALYZE` shows under 15% of the file downloaded.

### Task 6: Documentation and AWS drafts

**Files:** Create `README.md`, `docs/data-dictionary.md`, `docs/README.txt` (uploaded to the bucket root), `examples/get-to-know-a-dataset.ipynb`, `docs/aws/registry-entry.yaml`, `docs/aws/application.md`, `tests/test_docs.py`

- [ ] **Step 1: Failing test:** every column in the six `metadata` column lists has a dictionary entry, and the README and `README.txt` contain the disclaimer.
- [ ] **Step 2:** Write the dictionary from the Census TIGER/Line 2026 technical documentation. Say what a column means, never what its values look like today. Explain NAD83 and the Alaska `bbox` case.
- [ ] **Step 3:** README: what it is, the disclaimer, one DuckDB and one GeoPandas query, the layout, "pilot URLs are temporary".
- [ ] **Step 4:** Fill in AWS's notebook template from `awslabs/open-data-docs` and run it top to bottom against the public URL: no errors.
- [ ] **Step 5:** Registry entry in the format of `awslabs/open-data-registry`; `application.md` answers every field of the AWS form with measured sizes. The owner submits both.
- [ ] **Step 6:** `uv run pytest -m "not live"`: PASS. Show the diff.