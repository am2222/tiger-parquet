---
pretty_name: US Census TIGER/Line {year} as GeoParquet
license: other
license_name: public-domain
license_link: https://www.census.gov/programs-surveys/geography/technical-documentation/complete-technical-documentation/tiger-geo-line.html
language:
  - en
tags:
  - geospatial
  - geoparquet
  - census
  - tiger
  - boundaries
  - roads
  - united-states
configs:
  - config_name: STATE
    data_files: STATE/**/*.parquet
  - config_name: COUNTY
    default: true
    data_files: COUNTY/**/*.parquet
  - config_name: COUSUB
    data_files: COUSUB/**/*.parquet
  - config_name: SUBBARRIO
    data_files: SUBBARRIO/**/*.parquet
  - config_name: ESTATE
    data_files: ESTATE/**/*.parquet
  - config_name: COASTLINE
    data_files: COASTLINE/**/*.parquet
  - config_name: INTERNATIONALBOUNDARY
    data_files: INTERNATIONALBOUNDARY/**/*.parquet
  - config_name: TRACT
    data_files: TRACT/**/*.parquet
  - config_name: BG
    data_files: BG/**/*.parquet
  - config_name: TABBLOCK20
    data_files: TABBLOCK20/**/*.parquet
  - config_name: TABBLOCKSUFX
    data_files: TABBLOCKSUFX/**/*.parquet
  - config_name: ZCTA520
    data_files: ZCTA520/**/*.parquet
  - config_name: UAC20
    data_files: UAC20/**/*.parquet
  - config_name: PUMA20
    data_files: PUMA20/**/*.parquet
  - config_name: CBSA
    data_files: CBSA/**/*.parquet
  - config_name: CSA
    data_files: CSA/**/*.parquet
  - config_name: METDIV
    data_files: METDIV/**/*.parquet
  - config_name: PLACE
    data_files: PLACE/**/*.parquet
  - config_name: CONCITY
    data_files: CONCITY/**/*.parquet
  - config_name: CD
    data_files: CD/**/*.parquet
  - config_name: SLDL
    data_files: SLDL/**/*.parquet
  - config_name: SLDU
    data_files: SLDU/**/*.parquet
  - config_name: UNSD
    data_files: UNSD/**/*.parquet
  - config_name: ELSD
    data_files: ELSD/**/*.parquet
  - config_name: SCSD
    data_files: SCSD/**/*.parquet
  - config_name: SDADM
    data_files: SDADM/**/*.parquet
  - config_name: AIANNH
    data_files: AIANNH/**/*.parquet
  - config_name: AITSN
    data_files: AITSN/**/*.parquet
  - config_name: ANRC
    data_files: ANRC/**/*.parquet
  - config_name: TTRACT
    data_files: TTRACT/**/*.parquet
  - config_name: TBG
    data_files: TBG/**/*.parquet
  - config_name: PRIMARYROADS
    data_files: PRIMARYROADS/**/*.parquet
  - config_name: PRISECROADS
    data_files: PRISECROADS/**/*.parquet
  - config_name: ROADS
    data_files: ROADS/**/*.parquet
  - config_name: RAILS
    data_files: RAILS/**/*.parquet
  - config_name: ADDRFEAT
    data_files: ADDRFEAT/**/*.parquet
  - config_name: ADDR
    data_files: ADDR/**/*.parquet
  - config_name: ADDRFN
    data_files: ADDRFN/**/*.parquet
  - config_name: FEATNAMES
    data_files: FEATNAMES/**/*.parquet
  - config_name: AREAWATER
    data_files: AREAWATER/**/*.parquet
  - config_name: LINEARWATER
    data_files: LINEARWATER/**/*.parquet
  - config_name: AREALM
    data_files: AREALM/**/*.parquet
  - config_name: POINTLM
    data_files: POINTLM/**/*.parquet
  - config_name: MIL
    data_files: MIL/**/*.parquet
  - config_name: EDGES
    data_files: EDGES/**/*.parquet
  - config_name: FACES
    data_files: FACES/**/*.parquet
  - config_name: FACESAH
    data_files: FACESAH/**/*.parquet
  - config_name: FACESAL
    data_files: FACESAL/**/*.parquet
  - config_name: FACESMIL
    data_files: FACESMIL/**/*.parquet
---

# US Census TIGER/Line {year} as GeoParquet

Every layer of the U.S. Census Bureau's {year} TIGER/Line files as GeoParquet you can query in place: boundaries, blocks, roads,
rails, water, landmarks, addresses, edges and faces.

**This is not an official U.S. Census Bureau product.** The Bureau does not endorse it.

- Other years: https://huggingface.co/collections/hoja4090/us-census-tiger-line-as-geoparquet-6b37d46f2e642876051baf7a
- Documentation: https://am2222.github.io/tiger-parquet/
- Code and issues: https://github.com/am2222/tiger-parquet

## Layout

Folders and file names are the Census Bureau's: one Parquet file for each of its files. The state and county FIPS codes
in the names are also folders, which DuckDB and other tools read as the columns `state` and `county`.

```text
COUNTY/tl_{year}_us_county.parquet
TRACT/state=28/tl_{year}_28_tract.parquet
ROADS/state=28/county=049/tl_{year}_28049_roads.parquet
tiger.ddb                                          a DuckDB view on each layer
metadata/ROADS.json                                columns, row counts, checksums, source files
```

Columns and values are unchanged. The shape is in `geometry`, in NAD83 (EPSG:4269), and one column is added: `bbox`, the
shape's bounding box, which lets a query read only the part of a file it needs.

## Use it

```sql
INSTALL spatial; LOAD spatial;
ATTACH 'https://huggingface.co/datasets/hoja4090/TIGER{year}/resolve/main/tiger.ddb' AS tiger (READ_ONLY);

-- Roads of Hinds County, Mississippi
SELECT LINEARID, FULLNAME, geometry
FROM tiger.roads
WHERE state = '28' AND county = '049';
```

`tiger.ddb` is a small DuckDB database (1.5 or later) with a view on each layer, named after its folder. The data stays
in the Parquet files, and a query reads only what it needs. Always filter the county-level layers by `state`: they have
about 3,200 files, more than Hugging Face lets an anonymous user open in five minutes. Avoid wildcards such as
`ROADS/*/*/*.parquet`: listing the folders alone goes over its limit. To work
with a whole layer, download it: `hf download hoja4090/TIGER{year} --repo-type dataset --include "ROADS/**"`.

## Layers

| Folder | Layer | What it is |
|---|---|---|
| `STATE` | States | States, the District of Columbia, Puerto Rico and the Island Areas. |
| `COUNTY` | Counties | Counties and equivalent areas, such as parishes, boroughs and independent cities. |
| `COUSUB` | County subdivisions | Towns, townships and other divisions of counties. |
| `SUBBARRIO` | Subbarrios | Subdivisions of barrios in Puerto Rico. |
| `ESTATE` | Estates | Estates in the U.S. Virgin Islands. |
| `COASTLINE` | Coastline | The coastline of the United States. |
| `INTERNATIONALBOUNDARY` | International boundary | The boundary between the United States and its neighbors. |
| `TRACT` | Census tracts | Census tracts: small, relatively permanent statistical subdivisions of a county. |
| `BG` | Block groups | Statistical divisions of census tracts, made of census blocks. |
| `TABBLOCK20` | 2020 Census blocks | Census blocks of the 2020 Census, with their population and housing unit counts. |
| `TABBLOCKSUFX` | Current suffixed blocks | 2020 Census blocks, split with a suffix where a current boundary crosses them. |
| `ZCTA520` | ZIP Code Tabulation Areas | ZIP Code Tabulation Areas (ZCTAs) of the 2020 Census: areal approximations of USPS ZIP Code service areas. |
| `UAC20` | Urban areas | Urban areas of the 2020 Census. |
| `PUMA20` | Public Use Microdata Areas | Areas of at least 100,000 people used to publish Census microdata. |
| `CBSA` | Metropolitan and micropolitan areas | Core based statistical areas (CBSAs). |
| `CSA` | Combined statistical areas | Groups of adjacent metropolitan and micropolitan areas. |
| `METDIV` | Metropolitan divisions | Divisions of the largest metropolitan areas. |
| `PLACE` | Places | Incorporated places, such as cities and towns, and census designated places. |
| `CONCITY` | Consolidated cities | Cities whose government is merged with a county's. |
| `CD` | Congressional districts | Districts of the U.S. House of Representatives. |
| `SLDL` | State legislative districts, lower chamber | State house districts. Nebraska and the District of Columbia have none. |
| `SLDU` | State legislative districts, upper chamber | State senate districts. |
| `UNSD` | Unified school districts | School districts that cover all grades. |
| `ELSD` | Elementary school districts | School districts for lower grades. |
| `SCSD` | Secondary school districts | School districts for higher grades. |
| `SDADM` | Administrative school districts | School districts that only administer others. |
| `AIANNH` | American Indian, Alaska Native and Native Hawaiian areas | Reservations, trust lands, statistical areas and Hawaiian home lands. |
| `AITSN` | Tribal subdivisions | Subdivisions of American Indian areas. |
| `ANRC` | Alaska Native Regional Corporations | Regional corporations in Alaska. |
| `TTRACT` | Tribal census tracts | Census tracts defined within American Indian areas. |
| `TBG` | Tribal block groups | Block groups defined within American Indian areas. |
| `PRIMARYROADS` | Primary roads | Interstates and other limited-access highways. |
| `PRISECROADS` | Primary and secondary roads | Limited-access highways and main roads. A road that crosses a state line can be listed in both states. |
| `ROADS` | All roads | Every road, street and trail. A road in two counties is listed in both. |
| `RAILS` | Railroads | Railroads and other rail lines. |
| `ADDRFEAT` | Address range features | Street segments with the address ranges on each side. |
| `ADDR` | Address ranges | Address ranges of each edge. A table without shapes: join EDGES on TLID. |
| `ADDRFN` | Address range names | Links address ranges to street names. A table without shapes: join ADDR on ARID and FEATNAMES on LINEARID. |
| `FEATNAMES` | Feature names | All names of each edge. A table without shapes: join EDGES on TLID. |
| `AREAWATER` | Water areas | Lakes, ponds, wide rivers and other water areas. |
| `LINEARWATER` | Waterways | Rivers, streams, canals and ditches, as lines. |
| `AREALM` | Area landmarks | Parks, airports, campuses, cemeteries and other landmark areas. |
| `POINTLM` | Point landmarks | Landmarks recorded as a point. |
| `MIL` | Military installations | Military bases and other installations. |
| `EDGES` | All edges | Every line in TIGER: roads, rails, water and boundaries. An edge between two counties is listed in both. |
| `FACES` | Topological faces | The smallest areas in TIGER, with the code of every area each one belongs to. |
| `FACESAH` | Faces to water areas | Links faces to water areas. A table without shapes: join FACES on TFID and AREAWATER on HYDROID. |
| `FACESAL` | Faces to area landmarks | Links faces to area landmarks. A table without shapes: join FACES on TFID and AREALM on AREAID. |
| `FACESMIL` | Faces to military installations | Links faces to military installations. A table without shapes: join FACES on TFID and MIL on AREAID. |

## Updates

The files are checked against the Census Bureau's every day, and rebuilt when the Bureau reissues them. A file is
published only when its rows, values and shapes match the Bureau's.

## License

TIGER/Line data is a work of the U.S. Government and is in the public domain. Please credit the source: U.S. Census
Bureau, TIGER/Line Shapefiles. "TIGER/Line" is a registered trademark of the U.S. Census Bureau. The conversion code is
under the MIT License.
