# Quickstart

You need [DuckDB](https://duckdb.org) 1.5 or later. There is nothing to download and no account to create.

```sql
INSTALL spatial; LOAD spatial;
ATTACH 'https://huggingface.co/datasets/hoja4090/TIGER2026/resolve/main/tiger.ddb' AS tiger (READ_ONLY);

SELECT GEOID, NAMELSAD
FROM tiger.county
WHERE STATEFP = '28'
ORDER BY NAMELSAD;
```

## Where the files are

Each year is a Hugging Face dataset, such as [TIGER2026](https://huggingface.co/datasets/hoja4090/TIGER2026), with the
Census Bureau's own folders and file names. State and county FIPS codes are folders too.

```text
COUNTY/tl_2026_us_county.parquet
TRACT/state=28/tl_2026_28_tract.parquet
ROADS/state=28/county=049/tl_2026_28049_roads.parquet
tiger.ddb
metadata/ROADS.json
```

| For | Address |
|---|---|
| DuckDB, pandas, Polars | `hf://datasets/hoja4090/TIGER2026/` |
| Anything else | `https://huggingface.co/datasets/hoja4090/TIGER2026/resolve/main/` |

`tiger.ddb` is a DuckDB database with a view on each layer. The JSON of each layer holds its columns, and the row count,
checksum and Census source of every file.

## Next steps

- [DuckDB](./duckdb): filter by place, join your own points, export to other formats
- [Python](./python): GeoPandas
- [Schema Reference](/schema/): every dataset and column
