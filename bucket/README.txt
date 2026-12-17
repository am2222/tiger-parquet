tiger-parquet: US Census TIGER/Line as cloud-optimized GeoParquet

THIS IS NOT AN OFFICIAL U.S. CENSUS BUREAU PRODUCT. The Bureau does not endorse it.

Documentation: https://am2222.github.io/tiger-parquet/
Code and issues: https://github.com/am2222/tiger-parquet

LAYOUT

  tiger/geoparquet/year=<year>/layer=<layer>/<layer>.parquet   one national file per layer
  metadata/tiger/year=<year>/<layer>.json                       rows, checksum, columns, source files

Layers: state, county, tract, block_group, place, zcta

Each file is GeoParquet 1.1, sorted by location, with a bbox column for filtering. Coordinates are
NAD83 (EPSG:4269), longitude first. Columns are the Census Bureau's, unchanged.

EXAMPLE (DuckDB 1.5 or later)

  INSTALL spatial; LOAD spatial;
  SELECT GEOID, NAMELSAD
  FROM 's3://<this bucket>/tiger/geoparquet/year=2026/layer=county/county.parquet'
  WHERE STATEFP = '28';

UPDATES

The files are checked against the Census Bureau's every day and rebuilt in place when the Bureau
reissues them. A file is replaced only after its checks pass.

LICENSE

TIGER/Line data is a work of the U.S. Government and is in the public domain.
Source: U.S. Census Bureau, TIGER/Line Shapefiles. "TIGER/Line" is a registered trademark of the
U.S. Census Bureau. The conversion code is under the MIT License.
