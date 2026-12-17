# TIGER/Line Guide

TIGER/Line is the Census Bureau's public map of the United States: legal and statistical boundaries, roads, water and
addresses. Use it to draw boundaries, to find which tract or county a point is in, and to map Census statistics, which
join on `GEOID`.

## Dataset description

| Dataset | Identifier | How identifiers nest |
|---|---|---|
| [States](/schema/tiger/state) | `GEOID` | 2 digits: `28` |
| [Counties](/schema/tiger/county) | `GEOID` | state + 3 digits: `28049` |
| [Census tracts](/schema/tiger/tract) | `GEOID` | county + 6 digits |
| [Block groups](/schema/tiger/block_group) | `GEOID` | tract + 1 digit |
| [Places](/schema/tiger/place) | `GEOID` | state + 5 digits |
| [ZIP Code Tabulation Areas](/schema/tiger/zcta) | `GEOID20` | 5 digits, not nested in states or counties |

Roads, water, blocks, edges and address ranges are not here yet.

## Sources and licensing

Everything comes from the [2026 TIGER/Line Shapefiles](https://www2.census.gov/geo/tiger/TIGER2026/). See
[Attribution and Licensing](/attribution).

## How we build the dataset

1. **Download** every file of a layer. If one state is missing, the build stops.
2. **Merge** them into one table. Columns are not renamed, retyped or recoded.
3. **Sort** by location along a Hilbert curve, and write GeoParquet with a bounding box per feature.
4. **Check**, then publish. The row count must equal the count the Census files declare. Identifiers must be unique and
   shapes valid.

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
