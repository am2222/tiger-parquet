# tiger-parquet

Every layer of US Census TIGER/Line as GeoParquet, in the Census Bureau's own folders and with its columns unchanged.
Published on Hugging Face, one dataset per year: [TIGER2026](https://huggingface.co/datasets/hoja4090/TIGER2026) and
[TIGER2025](https://huggingface.co/datasets/hoja4090/TIGER2025).

**Not an official U.S. Census Bureau product.**

> Being filled: only `STATE` and `COUNTY` of 2025 and 2026 are published so far, of 49 layers.

## Build a layer

```sh
uv run tiger-parquet build COUNTY --year 2026              # into build/, as it is published
uv run tiger-parquet build ROADS --year 2026 --state 28    # one state only
uv run tiger-parquet coverage --year 2026                  # does Census have layers we don't?
```

Each Census zip becomes one Parquet file. Its rows, values and shapes are compared with the zip before it is published.
The only column added is `bbox`. To add a layer, see [docs/contributing.md](docs/contributing.md).

## Develop

```sh
uv run pytest                    # add -m "not live" to stay offline
cd docs && npm install && npm run dev
```

## Run it on GitHub

`Build` runs daily and publishes the files that Census changed. Finished files are skipped and failed ones are tried
again the next day. After three failed days in a row it opens an issue, and closes it after a good run. `Docs` then
rebuilds the site from the published metadata.

Setup:

1. For each year, create a public dataset on Hugging Face named after the Census folder, such as `TIGER2026`.
2. In the **Settings → Trusted Publishers** of each, add GitHub Actions with `repository` = `am2222/tiger-parquet`, `branch` =
   `main` and `workflow` = `build.yml`. No token is stored on GitHub.
3. On GitHub, set the repository variable `HF_OWNER` to the Hugging Face account, `hoja4090`, and Pages to use GitHub
   Actions. Until `HF_OWNER` is set, the daily run does nothing.

Then:

- Try one layer first: `gh workflow run build.yml -f layer=STATE -f years=2026`. Add `-f force=true` after changing the
  conversion code, since unchanged Census files are skipped.
- **A new TIGER/Line year:** do steps 1 and 2 for it, then add it to `YEARS` in `.github/workflows/build.yml`. If Census
  added, dropped or renamed a layer, the `coverage` job names it.
- **An older year**, once: steps 1 and 2, then `gh workflow run build.yml -f years=2024`. A year whose layers differ needs changes in
  `layers.py` first.
- GitHub pauses the daily run after 60 days without activity in the repository. Turn it back on with
  `gh workflow enable build.yml`.

## License

Code: MIT. TIGER/Line data: public domain. Source: U.S. Census Bureau.
