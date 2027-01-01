# TIGER/Line Guide

TIGER/Line is the Census Bureau's public map of the United States: legal and statistical boundaries, roads, water and
addresses. Use it to draw boundaries, to find which tract or county a point is in, and to map Census statistics, which
join on `GEOID`.

## Dataset description

| Dataset | Identifier | How identifiers nest |
|---|---|---|
| [States](/schema/tiger/STATE) | `GEOID` | 2 digits: `28` |
| [Counties](/schema/tiger/COUNTY) | `GEOID` | state + 3 digits: `28049` |
| [Census tracts](/schema/tiger/TRACT) | `GEOID` | county + 6 digits |
| [Block groups](/schema/tiger/BG) | `GEOID` | tract + 1 digit |
| [Places](/schema/tiger/PLACE) | `GEOID` | state + 5 digits |
| [ZIP Code Tabulation Areas](/schema/tiger/ZCTA520) | `GEOID20` | 5 digits, not nested in states or counties |

These are the most used. [All 49 layers](/schema/) are here, and some work together:

| To find | Join |
|---|---|
| The address ranges of a street | `EDGES` and `ADDR` on `TLID` |
| All names of a road | `EDGES` and `FEATNAMES` on `TLID` |
| The blocks, districts and places on each side of a line | `EDGES` on `TFIDL` or `TFIDR`, and `FACES` on `TFID` |
| The faces of a lake | `AREAWATER` and `FACESAH` on `HYDROID`, then `FACES` on `TFID` |

A road, river or edge on a county line is in both counties' files. Use `SELECT DISTINCT` when you count them across counties.

## Sources and licensing

Everything comes from the [TIGER/Line Shapefiles](https://www2.census.gov/geo/tiger/). See
[Attribution and Licensing](/attribution).

## How we build the dataset

1. **Download** each Census file. If a layer lacks a state it should have, the build stops.
2. **Convert** it to one GeoParquet file. Columns are not renamed, retyped or recoded, and no rows are dropped. Rows are
   sorted by location, and `bbox`, the bounding box of each shape, is added.
3. **Check**, then publish. The rows, values and shapes must be the same as in the Census file.

## Coverage and data quality

- The 50 states, the District of Columbia, Puerto Rico and the Island Areas.
- Coordinates are NAD83 (EPSG:4269), as the Bureau publishes them. They are not converted to WGS 84.
- Boundaries extend over water to their legal limit, so coastal areas look larger than the land.
- Alaska's Aleutian Islands cross the 180° meridian. A feature on both sides has a `bbox` that spans the whole world, so
  a `bbox` filter can return it for an area it is not in. Add `ST_Intersects` to remove it.

## Release artifacts and updates

The Bureau releases TIGER/Line once a year and sometimes reissues files. See [Releases](/releases).

## Data access and retrieval

See the [Quickstart](/getting-data/), [DuckDB](/getting-data/duckdb) and [Python](/getting-data/python).
