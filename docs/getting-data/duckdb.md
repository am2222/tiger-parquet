# DuckDB

Once per session, load `spatial` and attach the year you want. `tiger.ddb` is a small database with a view on each
layer. The data stays in the Parquet files, and a query reads only what it needs.

```sql
INSTALL spatial; LOAD spatial;
ATTACH 'https://huggingface.co/datasets/hoja4090/TIGER2026/resolve/main/tiger.ddb' AS tiger (READ_ONLY);
```

The views are named after the [layers](/schema/): `tiger.county`, `tiger.tract`, `tiger.roads`. `SHOW ALL TABLES` lists them.

## Features in an area

Filter on `state`, and DuckDB opens only that state's files. Filter on `bbox` too, and it skips the parts of them that are elsewhere.

```sql
SELECT GEOID, NAMELSAD, geometry
FROM tiger.tract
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
FROM tiger.tract
WHERE state = '28'
  AND bbox.xmin <= -90.1848 AND bbox.xmax >= -90.1848
  AND bbox.ymin <= 32.2988 AND bbox.ymax >= 32.2988
  AND ST_Intersects(geometry, ST_Point(-90.1848, 32.2988)::GEOMETRY('EPSG:4269'));
```

## All of one state

```sql
SELECT GEOID, NAME, ALAND
FROM tiger.place
WHERE state = '28'
ORDER BY ALAND DESC
LIMIT 10;
```

## One county

Roads, water, edges, faces and addresses have one file per county. Filter on both codes:

```sql
SELECT LINEARID, FULLNAME, geometry
FROM tiger.roads
WHERE state = '28' AND county = '049';
```

`state` and `county` come from the folder names, `state=28/county=049`. They tell apart a road that is in two counties.

::: warning Filter county layers by state
A county layer has about 3,200 files. Hugging Face lets an anonymous user make 3,000 requests in five minutes, so
a query over the whole country would likely fail with error 429. Download the layer instead:

```sh
hf download hoja4090/TIGER2026 --repo-type dataset --include "ROADS/**" --local-dir tiger
```

Wildcards such as `ROADS/*/*/*.parquet` have a lower limit, 500 requests in five minutes, and use one or more for each
folder. `tiger.ddb` names the files, so it needs none.

A free [Hugging Face token](https://huggingface.co/settings/tokens) raises the limit to 5,000:
`CREATE SECRET hf (TYPE huggingface, TOKEN 'hf_...');`
:::

## Areas inside another area

Tracts do not follow city or district lines, so decide how much of a tract must be inside. This finds the tracts that are
more than half in the city of Jackson:

```sql
SELECT t.GEOID, ST_Area(ST_Intersection(t.geometry, p.geometry)) / ST_Area(t.geometry) AS share
FROM tiger.tract t
JOIN tiger.place p ON ST_Intersects(t.geometry, p.geometry)
WHERE t.state = '28' AND p.state = '28' AND p.NAME = 'Jackson' AND share > 0.5;
```

Any two layers work the same way, such as `tiger.cd` for congressional districts or `tiger.unsd` for school districts.

## Compare two years

Each year is its own dataset with its own `tiger.ddb`. Attach both:

```sql
ATTACH 'https://huggingface.co/datasets/hoja4090/TIGER2025/resolve/main/tiger.ddb' AS tiger2025 (READ_ONLY);

SELECT GEOID, NAMELSAD FROM tiger.county
WHERE GEOID NOT IN (SELECT GEOID FROM tiger2025.county);
```

## Export

```sql
COPY (
  SELECT GEOID, NAMELSAD, geometry
  FROM tiger.county
  WHERE STATEFP = '28'
) TO 'mississippi_counties.gpkg' (FORMAT gdal, DRIVER 'GPKG');
```

Use `DRIVER 'GeoJSON'` or `DRIVER 'ESRI Shapefile'` for other formats.
