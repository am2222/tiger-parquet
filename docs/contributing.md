# Add a Layer

A layer is one call in
[`src/tiger_parquet/layers.py`](https://github.com/am2222/tiger-parquet/blob/main/src/tiger_parquet/layers.py), named after
its Census folder:

```python
layer(
    "PUMA20",
    "Public Use Microdata Areas",
    "Areas used to publish Census microdata.",
    "GEOID20",
    states=STATES - {"60"},
)
```

| Part | What it is |
|---|---|
| `"PUMA20"` | the folder on the Census Bureau's server, and in our datasets |
| title and description | the docs page |
| `"GEOID20"` | the columns to look a row up by |
| `states` | the states that must have a file, all 56 if you leave it out. `SOME` accepts any |
| `columns` | definitions that the Census Bureau's metadata lacks. The build says so when one is missing |

Whether there is one file for the country, one per state or one per county follows from the Census file names.

Build and check it, then add it to the two lists in `huggingface/README.md`:

```sh
uv run tiger-parquet build PUMA20 --year 2026
```

Once merged, the daily build publishes the layer.
