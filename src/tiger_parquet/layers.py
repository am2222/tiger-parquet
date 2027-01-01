"""Every TIGER/Line layer. To add one, add a call: the build, checks, upload and docs page follow from it."""

from tiger_parquet.registry import SOME, STATES, layer

NO_AMERICAN_SAMOA = STATES - {"60"}

# Nation, states and counties
layer("STATE", "States", "States, the District of Columbia, Puerto Rico and the Island Areas.", "GEOID")
layer(
    "COUNTY",
    "Counties",
    "Counties and equivalent areas, such as parishes, boroughs and independent cities.",
    "GEOID",
)
layer("COUSUB", "County subdivisions", "Towns, townships and other divisions of counties.", "GEOID")
layer("SUBBARRIO", "Subbarrios", "Subdivisions of barrios in Puerto Rico.", "GEOID", states={"72"})
layer("ESTATE", "Estates", "Estates in the U.S. Virgin Islands.", "GEOID", states={"78"})
layer("COASTLINE", "Coastline", "The coastline of the United States.", "NAME", "MTFCC")
layer(
    "INTERNATIONALBOUNDARY",
    "International boundary",
    "The boundary between the United States and its neighbors.",
    "IBTYPE",
    "MTFCC",
)

# Statistical areas
layer(
    "TRACT",
    "Census tracts",
    "Census tracts: small, relatively permanent statistical subdivisions of a county.",
    "GEOID",
)
layer("BG", "Block groups", "Statistical divisions of census tracts, made of census blocks.", "GEOID")
layer(
    "TABBLOCK20",
    "2020 Census blocks",
    "Census blocks of the 2020 Census, with their population and housing unit counts.",
    "GEOID20",
)
layer(
    "TABBLOCKSUFX",
    "Current suffixed blocks",
    "2020 Census blocks, split with a suffix where a current boundary crosses them.",
    "GEOID",
    columns={"SUFFIXCE": "Current census block suffix, empty for a block that is not split"},
)
layer(
    "ZCTA520",
    "ZIP Code Tabulation Areas",
    "ZIP Code Tabulation Areas (ZCTAs) of the 2020 Census: areal approximations of USPS ZIP Code service areas.",
    "GEOID20",
)
layer("UAC20", "Urban areas", "Urban areas of the 2020 Census.", "GEOID20")
layer(
    "PUMA20",
    "Public Use Microdata Areas",
    "Areas of at least 100,000 people used to publish Census microdata.",
    "GEOID20",
    states=STATES - {"60", "69", "78"},
)
layer("CBSA", "Metropolitan and micropolitan areas", "Core based statistical areas (CBSAs).", "GEOID")
layer("CSA", "Combined statistical areas", "Groups of adjacent metropolitan and micropolitan areas.", "GEOID")
layer("METDIV", "Metropolitan divisions", "Divisions of the largest metropolitan areas.", "GEOID")

# Places, districts and schools
layer(
    "PLACE",
    "Places",
    "Incorporated places, such as cities and towns, and census designated places.",
    "GEOID",
)
layer(
    "CONCITY",
    "Consolidated cities",
    "Cities whose government is merged with a county's.",
    "GEOID",
    states=SOME,
)
layer("CD", "Congressional districts", "Districts of the U.S. House of Representatives.", "GEOID")
layer(
    "SLDL",
    "State legislative districts, lower chamber",
    "State house districts. Nebraska and the District of Columbia have none.",
    "GEOID",
    states=STATES - {"11", "31", "60", "66", "69", "78"},
)
layer(
    "SLDU",
    "State legislative districts, upper chamber",
    "State senate districts.",
    "GEOID",
    states=STATES - {"60", "66", "69", "78"},
)
layer("UNSD", "Unified school districts", "School districts that cover all grades.", "GEOID")
layer("ELSD", "Elementary school districts", "School districts for lower grades.", "GEOID", states=SOME)
layer("SCSD", "Secondary school districts", "School districts for higher grades.", "GEOID", states=SOME)
layer(
    "SDADM",
    "Administrative school districts",
    "School districts that only administer others.",
    "GEOID",
    states=SOME,
)

# American Indian, Alaska Native and Native Hawaiian areas
layer(
    "AIANNH",
    "American Indian, Alaska Native and Native Hawaiian areas",
    "Reservations, trust lands, statistical areas and Hawaiian home lands.",
    "GEOID",
)
layer("AITSN", "Tribal subdivisions", "Subdivisions of American Indian areas.", "GEOID")
layer(
    "ANRC", "Alaska Native Regional Corporations", "Regional corporations in Alaska.", "GEOID", states={"02"}
)
layer("TTRACT", "Tribal census tracts", "Census tracts defined within American Indian areas.", "GEOID")
layer("TBG", "Tribal block groups", "Block groups defined within American Indian areas.", "GEOID")

# Roads, rails and addresses
layer("PRIMARYROADS", "Primary roads", "Interstates and other limited-access highways.", "LINEARID")
layer(
    "PRISECROADS",
    "Primary and secondary roads",
    "Limited-access highways and main roads. A road that crosses a state line can be listed in both states.",
    "LINEARID",
)
layer(
    "ROADS",
    "All roads",
    "Every road, street and trail. A road in two counties is listed in both.",
    "LINEARID",
)
layer("RAILS", "Railroads", "Railroads and other rail lines.", "LINEARID")
layer(
    "ADDRFEAT",
    "Address range features",
    "Street segments with the address ranges on each side.",
    "TLID",
    states=NO_AMERICAN_SAMOA,
)
layer(
    "ADDR",
    "Address ranges",
    "Address ranges of each edge. A table without shapes: join EDGES on TLID.",
    "ARID",
    states=NO_AMERICAN_SAMOA,
)
layer(
    "ADDRFN",
    "Address range names",
    "Links address ranges to street names. A table without shapes: join ADDR on ARID and FEATNAMES on LINEARID.",
    "ARID",
    "LINEARID",
    states=NO_AMERICAN_SAMOA,
)
layer(
    "FEATNAMES",
    "Feature names",
    "All names of each edge. A table without shapes: join EDGES on TLID.",
    "TLID",
    "LINEARID",
)

# Water and landmarks
layer("AREAWATER", "Water areas", "Lakes, ponds, wide rivers and other water areas.", "HYDROID")
layer("LINEARWATER", "Waterways", "Rivers, streams, canals and ditches, as lines.", "LINEARID")
layer("AREALM", "Area landmarks", "Parks, airports, campuses, cemeteries and other landmark areas.", "AREAID")
layer("POINTLM", "Point landmarks", "Landmarks recorded as a point.", "POINTID")
layer("MIL", "Military installations", "Military bases and other installations.", "AREAID")

# The topology everything else is built from
layer(
    "EDGES",
    "All edges",
    "Every line in TIGER: roads, rails, water and boundaries. An edge between two counties is listed in both.",
    "TLID",
)
layer(
    "FACES",
    "Topological faces",
    "The smallest areas in TIGER, with the code of every area each one belongs to.",
    "TFID",
)
layer(
    "FACESAH",
    "Faces to water areas",
    "Links faces to water areas. A table without shapes: join FACES on TFID and AREAWATER on HYDROID.",
    "TFID",
    "HYDROID",
)
layer(
    "FACESAL",
    "Faces to area landmarks",
    "Links faces to area landmarks. A table without shapes: join FACES on TFID and AREALM on AREAID.",
    "TFID",
    "AREAID",
)
layer(
    "FACESMIL",
    "Faces to military installations",
    "Links faces to military installations. A table without shapes: join FACES on TFID and MIL on AREAID.",
    "TFID",
    "AREAID",
)
