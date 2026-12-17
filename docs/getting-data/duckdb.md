# DuckDB

Load `spatial` once per session.

```sql
INSTALL spatial; LOAD spatial;
```

## Features in an area

Filter on `bbox`. DuckDB then skips the parts of the file that are elsewhere.

```sql
SELECT GEOID, NAMELSAD, geometry
FROM 'https://tiger-parquet-pilot.s3.us-west-2.amazonaws.com/tiger/geoparquet/year=2026/layer=tract/tract.parquet'
WHERE bbox.xmin <= -90.05 AND bbox.xmax >= -90.35
  AND bbox.ymin <= 32.45 AND bbox.ymax >= 32.20;
```

::: tip
This returns every feature whose bounding box meets the area, including some just outside it. Add `ST_Intersects` for an exact answer.
:::

## Which tract is a point in?

```sql
SELECT GEOID, NAMELSAD
FROM 'https://tiger-parquet-pilot.s3.us-west-2.amazonaws.com/tiger/geoparquet/year=2026/layer=tract/tract.parquet'
WHERE bbox.xmin <= -90.1848 AND bbox.xmax >= -90.1848
  AND bbox.ymin <= 32.2988 AND bbox.ymax >= 32.2988
  AND ST_Intersects(geometry, ST_Point(-90.1848, 32.2988)::GEOMETRY('EPSG:4269'));
```

## All of one state

```sql
SELECT GEOID, NAME, ALAND
FROM 'https://tiger-parquet-pilot.s3.us-west-2.amazonaws.com/tiger/geoparquet/year=2026/layer=place/place.parquet'
WHERE STATEFP = '28'
ORDER BY ALAND DESC
LIMIT 10;
```

## Export

```sql
COPY (
  SELECT GEOID, NAMELSAD, geometry
  FROM 'https://tiger-parquet-pilot.s3.us-west-2.amazonaws.com/tiger/geoparquet/year=2026/layer=county/county.parquet'
  WHERE STATEFP = '28'
) TO 'mississippi_counties.gpkg' (FORMAT gdal, DRIVER 'GPKG');
```

Use `DRIVER 'GeoJSON'` or `DRIVER 'ESRI Shapefile'` for other formats.
