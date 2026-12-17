"""TIGER/Line datasets. To add one, add a function: the build, checks, upload and docs page follow from it."""

from tiger_parquet.registry import dataset
from tiger_parquet.sources import Tiger


@dataset(title="States", id="GEOID")
def state(tiger: Tiger):
    """States, the District of Columbia, Puerto Rico and the Island Areas."""
    return tiger.national("STATE")


@dataset(title="Counties", id="GEOID")
def county(tiger: Tiger):
    """Counties and equivalent areas, such as parishes, boroughs and independent cities."""
    return tiger.national("COUNTY")


@dataset(title="Census tracts", id="GEOID")
def tract(tiger: Tiger):
    """Census tracts: small, relatively permanent statistical subdivisions of a county."""
    return tiger.by_state("TRACT")


@dataset(title="Block groups", id="GEOID")
def block_group(tiger: Tiger):
    """Block groups: statistical divisions of census tracts, made of census blocks."""
    return tiger.by_state("BG")


@dataset(title="Places", id="GEOID")
def place(tiger: Tiger):
    """Incorporated places, such as cities and towns, and census designated places."""
    return tiger.by_state("PLACE")


@dataset(title="ZIP Code Tabulation Areas", id="GEOID20")
def zcta(tiger: Tiger):
    """ZIP Code Tabulation Areas (ZCTAs) of the 2020 Census: areal approximations of USPS ZIP Code service areas."""
    return tiger.national("ZCTA520")
