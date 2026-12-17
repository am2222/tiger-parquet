# Quickstart

You need [DuckDB](https://duckdb.org) 1.5 or later. There is nothing to download and no account to create.

```sql
INSTALL spatial; LOAD spatial;

SELECT GEOID, NAMELSAD
FROM 'https://tiger-parquet-pilot.s3.us-west-2.amazonaws.com/tiger/geoparquet/year=2026/layer=county/county.parquet'
WHERE STATEFP = '28'
ORDER BY NAMELSAD;
```

::: warning Pilot
This is a pilot. The `tiger-parquet-pilot` addresses will change when the data moves to its permanent home.
:::

## Where the files are

```text
https://tiger-parquet-pilot.s3.us-west-2.amazonaws.com/
  tiger/geoparquet/year=2026/layer=<layer>/<layer>.parquet
  metadata/tiger/year=2026/<layer>.json
```

| Provider | Location |
|---|---|
| HTTPS | `https://tiger-parquet-pilot.s3.us-west-2.amazonaws.com/tiger/geoparquet/` |
| Amazon S3 | `s3://tiger-parquet-pilot/tiger/geoparquet/` (region `us-west-2`) |

The JSON beside each file holds its row count, checksum, columns, and the Census files it was built from.

## Next steps

- [DuckDB](./duckdb): filter by place, join your own points, export to other formats
- [Python](./python): GeoPandas
- [Schema Reference](/schema/): every dataset and column
