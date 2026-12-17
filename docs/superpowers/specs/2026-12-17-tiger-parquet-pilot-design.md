# tiger-parquet pilot: design

Approved 2026-12-17. Items marked *(call)* were settled while writing this up and can be changed.

## Why
Census TIGER/Line 2026 is 48.2 GB in 33,221 zip files across 49 layers, many split by county. None can be queried in place. Existing Parquet copies are partial; the tract file we tested has one row group, so a city query downloads 94% of it. AWS Open Data confirmed that an individual may apply to sponsor hosting. The pilot gives that application working files and documentation.

## Goals
- 2026 states, counties, tracts, block groups, places and ZCTAs as GeoParquet that anyone can query over HTTPS.
- A repeatable GitHub Actions build that publishes a layer only when its checks pass.
- Drafts of what AWS wants within two weeks of acceptance: data dictionary, tutorial notebook, registry entry.

## Not in the pilot
Roads, water, blocks, edges, faces; older years; the 1 km grid; ACS and decennial tables; a custom domain.

## Must not happen
A partial or wrong layer published as if complete; changed or dropped Census columns; anything suggesting this is an official Census product.

## Approaches considered
- **Conversion:** DuckDB with Python (chosen): reads, merges, sorts and checks in one tool. GDAL: more format options, but needs separate tooling for checks.
- **Hosting:** pilot bucket, then apply (chosen). Applying first: nothing to show. Source Cooperative: needs beta approval, price unconfirmed.
- **Splitting files:** by size (chosen, below). Copying the Census county layout: thousands of small files, slow to query nationally.

## Files
- Layout *(call: product first, so other Census data can be added later)*:
  `tiger/geoparquet/year=2026/layer=tract/tract.parquet`, `metadata/tiger/year=2026/tract.json`, `README.txt`.
- Layers up to about 1 GB zipped are one national file. That covers the whole pilot.
- Larger layers later (roads, edges, faces, blocks, linear and area water, address ranges) are split by state, never by county: `layer=road/state=28/road.parquet`. `state` is the two-digit FIPS code. The county is still filterable through its column, or is added from the source file name where the layer has none.
- Every Census column keeps its name, type and value; codes stay text, so leading zeros survive. DuckDB's own `OGC_FID` is dropped.
- Geometry column `geometry`, in NAD83 (EPSG:4269) as Census publishes it *(call: no reprojection)*, plus a `bbox` struct (`xmin, ymin, xmax, ymax`) declared as the GeoParquet covering.
- Sorted along a Hilbert curve; zstd; 2,048 rows per row group.

Measured on all 85,529 tracts: 333 MB, built in about 7 s. Share of the file in row groups a city query touches:

| Rows per group | Jackson | New York | Los Angeles | Chicago |
|---|---|---|---|---|
| 2,048 | 9.2% | 3.9% | 12.5% | 5.2% |
| 4,096 | 13.1% | 5.9% | 20.6% | 9.4% |
| 10,240 | 56.8% | 21.6% | 39.0% | 22.2% |

## Adding a dataset
Requested by the owner: a dataset is one function. Its name is the layer, its docstring the description, its parameter's type the source, and it returns the files to read:

```python
@dataset(title="Counties", id="GEOID")
def county(tiger: Tiger):
    """Counties and equivalent areas."""
    return tiger.national("COUNTY")
```

Download, build, checks, upload and the docs page are shared. A new source is a class with a `product` name, built with a year.

## Documentation
Requested by the owner: a VitePress site that follows Overture's structure (Getting Started, Schema Reference, Guides, Attribution and Licensing, Releases). Dataset pages, menu entries and release rows are generated from the metadata JSON of each build. Column definitions are the Census Bureau's own, read from the XML in every source zip; a column without one stops the build.

## Checks before publishing
Row count equals the sum of the DBF record counts in the source zips; IDs are unique and not null; geometry is present and valid; every expected state file is there; columns match the source; for tracts, each of the four city boxes above touches at most 15% of the file. *(The approved target was 10%; Los Angeles is 12.5% at DuckDB's smallest row group.)*

## Running it
- One GitHub Actions job per layer. A daily run compares Census file dates with the published metadata and rebuilds only changed layers (Census reissued some 2026 files on November 9). Daily, so a layer that failed is tried again the next day. Three failed days in a row open one issue.
- Data uploads first, metadata last. A failed check uploads nothing.
- GitHub gets short-lived AWS access through OIDC. No stored keys.

## Hosting
Pilot bucket `tiger-parquet-pilot` in `us-west-2`, in the owner's personal AWS account, public read, CORS open, with a 10 USD monthly budget alert. The sponsored bucket will be in a new AWS account used for nothing else, as AWS requires, with its own name. Pilot URLs are labelled temporary.

## Other Census data
The layout has room for it. AWS sponsorship covers the approved dataset, so ask AWS before adding another product to the sponsored bucket.
