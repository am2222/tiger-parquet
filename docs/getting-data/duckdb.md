# DuckDB

Load `spatial` once per session.

```sql
INSTALL spatial; LOAD spatial;
```

## Features in an area

Filter on `state`, and DuckDB opens only that state's files. Filter on `bbox` too, and it skips the parts of them that are elsewhere.

```sql
SELECT GEOID, NAMELSAD, geometry
FROM read_parquet('hf://datasets/hoja4090/TIGER2026/TRACT/*/*.parquet', hive_types_autocast = false)
WHERE state = '28'
  AND bbox.xmin <= -90.05 AND bbox.xmax >= -90.35
  AND bbox.ymin <= 32.45 AND bbox.ymax >= 32.20;
```

::: tip
This returns every feature whose bounding box meets the area, including some just outside it. Add `ST_Intersects` for an exact answer.
:::

## Which tract is a point in?

```sql
SELECT GEOID, NAMELSAD
FROM read_parquet('hf://datasets/hoja4090/TIGER2026/TRACT/*/*.parquet', hive_types_autocast = false)
WHERE state = '28'
  AND bbox.xmin <= -90.1848 AND bbox.xmax >= -90.1848
  AND bbox.ymin <= 32.2988 AND bbox.ymax >= 32.2988
  AND ST_Intersects(geometry, ST_Point(-90.1848, 32.2988)::GEOMETRY('EPSG:4269'));
```

## All of one state

```sql
SELECT GEOID, NAME, ALAND
FROM read_parquet('hf://datasets/hoja4090/TIGER2026/PLACE/*/*.parquet', hive_types_autocast = false)
WHERE state = '28'
ORDER BY ALAND DESC
LIMIT 10;
```

## One county

Roads, water, edges, faces and addresses have one file per county. Filter on both codes:

```sql
SELECT LINEARID, FULLNAME, geometry
FROM read_parquet('hf://datasets/hoja4090/TIGER2026/ROADS/*/*/*.parquet', hive_types_autocast = false)
WHERE state = '28' AND county = '049';
```

`state` and `county` come from the folder names, `state=28/county=049`. They tell apart a road that is in two counties.
`hive_types_autocast = false` keeps them as text, so `01` keeps its zero.

::: warning Filter county layers by state
A county layer has about 3,200 files. Hugging Face lets an anonymous user make 3,000 requests in five minutes, so
a query over the whole country would likely fail with error 429. Download the layer instead:

```sh
hf download hoja4090/TIGER2026 --repo-type dataset --include "ROADS/**" --local-dir tiger
```

A free [Hugging Face token](https://huggingface.co/settings/tokens) raises the limit to 5,000:
`CREATE SECRET hf (TYPE huggingface, TOKEN 'hf_...');`
:::

## Compare two years

Each year is its own dataset, so list them. Add `filename = true` to see which year a row comes from.

```sql
SELECT GEOID, count(*) AS years
FROM read_parquet([
  'hf://datasets/hoja4090/TIGER2025/COUNTY/*.parquet',
  'hf://datasets/hoja4090/TIGER2026/COUNTY/*.parquet'
], union_by_name = true)
GROUP BY GEOID HAVING years = 1;
```

## Export

```sql
COPY (
  SELECT GEOID, NAMELSAD, geometry
  FROM 'hf://datasets/hoja4090/TIGER2026/COUNTY/tl_2026_us_county.parquet'
  WHERE STATEFP = '28'
) TO 'mississippi_counties.gpkg' (FORMAT gdal, DRIVER 'GPKG');
```

Use `DRIVER 'GeoJSON'` or `DRIVER 'ESRI Shapefile'` for other formats.
