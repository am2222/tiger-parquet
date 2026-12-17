# tiger-parquet

US Census TIGER/Line as cloud-optimized GeoParquet: one national file per layer, sorted by location, with the Census
Bureau's columns unchanged.

**Not an official U.S. Census Bureau product.**

> Pilot, not published yet: 2026 states, counties, tracts, block groups, places and ZIP Code Tabulation Areas.

## Build a dataset

```sh
uv run tiger-parquet build county --year 2026   # build/county.parquet and build/county.json
```

## Add a dataset

```python
@dataset(title="Counties", id="GEOID")
def county(tiger: Tiger):
    """Counties and equivalent areas, such as parishes, boroughs and independent cities."""
    return tiger.national("COUNTY")
```

The download, checks, upload and docs page follow from it. See [docs/contributing.md](docs/contributing.md).

## Develop

```sh
uv run pytest                    # add -m "not live" to stay offline
cd docs && npm install && npm run dev
```

## Run it on GitHub

`Build` runs daily and publishes the datasets whose Census files changed. Finished datasets are skipped and failed ones
are tried again the next day. After three failed days in a row it opens an issue, and closes it after a good run.
`Docs` then rebuilds the site from the published metadata.

- Setup: repository variables `BUCKET` and `AWS_ROLE_ARN`, and Pages with GitHub Actions as its source. Until `BUCKET`
  is set, the daily run does nothing.
- One dataset by hand: `gh workflow run build.yml -f dataset=state`. Add `-f force=true` after changing the conversion
  code, since unchanged Census files are skipped.
- A new TIGER/Line year: change `YEAR` in `.github/workflows/build.yml`.
- GitHub pauses the daily run after 60 days without activity in the repository. Turn it back on with
  `gh workflow enable build.yml`.

## License

Code: MIT. TIGER/Line data: public domain. Source: U.S. Census Bureau.
