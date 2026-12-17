# Add a Dataset

A dataset is one function in
[`src/tiger_parquet/datasets/tiger.py`](https://github.com/am2222/tiger-parquet/blob/main/src/tiger_parquet/datasets/tiger.py):

```python
@dataset(title="Counties", id="GEOID")
def county(tiger: Tiger):
    """Counties and equivalent areas, such as parishes, boroughs and independent cities."""
    return tiger.national("COUNTY")
```

| Part | What it becomes |
|---|---|
| The function's name | the `layer` in the path |
| `title` and the docstring | the docs page |
| `id` | the column that must be unique |
| `tiger: Tiger` | the source, ready for the year being built |
| `tiger.national("COUNTY")` | one file for the country |
| `tiger.by_state("TRACT")` | one file per state, merged into one dataset |

Build and check it:

```sh
uv run tiger-parquet build county --year 2026
```

Then copy `build/county.json` to `docs/metadata/tiger/year=2026/`. The docs page, menu entry and release row come from it.
Once merged, the daily build publishes the dataset.
Column definitions come from the Census Bureau's metadata. If one is missing, the build says so, and you add it with
`columns={"NAME": "..."}`.

## A new source

A source is a class with a `product` name, built with a year. Its methods return the files to read. See `Tiger` in
[`sources.py`](https://github.com/am2222/tiger-parquet/blob/main/src/tiger_parquet/sources.py).
