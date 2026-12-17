"""Where the files come from. A source is a class built with a year; its methods say which files a dataset needs."""

from __future__ import annotations

import re
import struct
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

# 50 states, DC, American Samoa, Guam, Northern Mariana Islands, Puerto Rico, U.S. Virgin Islands
STATE_FIPS = frozenset(f"{n:02}" for n in range(1, 57) if n not in (3, 7, 14, 43, 52)) | {
    "60",
    "66",
    "69",
    "72",
    "78",
}
_GFC = {"gfc": "http://www.isotc211.org/2005/gfc", "gco": "http://www.isotc211.org/2005/gco"}
_HEADERS = {"User-Agent": "tiger-parquet (+https://github.com/am2222/tiger-parquet)"}


class SourceError(Exception):
    """The source does not have what a dataset needs. Nothing is built from a partial source."""


@dataclass(frozen=True)
class Files:
    """The files a dataset is made of: all of them, or the build stops."""

    url: str  # the directory page that lists them
    names: tuple[str, ...]


@dataclass(frozen=True)
class SourceFile:
    name: str
    url: str
    modified: str  # as the directory page shows it; a new date means the file was reissued


class Tiger:
    """TIGER/Line shapefiles of one year."""

    product = "tiger"
    title = "TIGER/Line"

    def __init__(self, year: int):
        self.year = year
        self.root = f"https://www2.census.gov/geo/tiger/TIGER{year}/"

    def national(self, directory: str) -> Files:
        """One file for the whole country: COUNTY -> tl_<year>_us_county.zip"""
        return Files(f"{self.root}{directory}/", (f"tl_{self.year}_us_{directory.lower()}.zip",))

    def by_state(self, directory: str) -> Files:
        """One file per state and territory: TRACT -> tl_<year>_28_tract.zip, ... They become one dataset."""
        names = tuple(f"tl_{self.year}_{fips}_{directory.lower()}.zip" for fips in sorted(STATE_FIPS))
        return Files(f"{self.root}{directory}/", names)


def parse_listing(html: str, files: Files) -> list[SourceFile]:
    dates = dict(
        re.findall(r'href="([^"/]+\.zip)"(?:(?!href=).)*?(\d{4}-\d\d-\d\d \d\d:\d\d)', html, re.DOTALL)
    )
    missing = [n for n in files.names if n not in dates]
    if missing:
        raise SourceError(
            f"{files.url} does not list {len(missing)} of {len(files.names)} files: {', '.join(missing[:5])}"
        )
    return [SourceFile(n, files.url + n, dates[n]) for n in files.names]


def _get(url: str, tries: int, wait: float) -> bytes:
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=_HEADERS), timeout=120) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt == tries:
                raise SourceError(f"{url}: {e}") from e
            time.sleep(wait * 2**attempt)
    raise AssertionError("unreachable")


def list_files(files: Files) -> list[SourceFile]:
    return parse_listing(_get(files.url, 3, 2).decode("utf-8", "replace"), files)


def _download_one(file: SourceFile, dest: Path, wait: float) -> Path:
    path = dest / file.name
    for attempt in range(1, 4):  # a cut-off zip, or a web page sent instead of one, is worth another try
        path.write_bytes(_get(file.url, 3, wait))
        if zipfile.is_zipfile(path):
            return path
        time.sleep(wait * 2**attempt)
    raise SourceError(f"{file.url} is not a zip file")


def download(files: list[SourceFile], dest: Path, wait: float = 2) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(lambda f: _download_one(f, dest, wait), files))


def _member(zip_path: Path, suffix: str) -> bytes:
    with zipfile.ZipFile(zip_path) as z:
        names = [n for n in z.namelist() if n.lower().endswith(suffix)]
        if len(names) != 1:
            raise SourceError(f"{zip_path.name}: expected one *{suffix}, found {len(names)}")
        return z.read(names[0])


def dbf_rows(zip_path: Path) -> int:
    """The row count the shapefile declares, read without DuckDB so it can check DuckDB's."""
    return struct.unpack_from("<I", _member(zip_path, ".dbf"), 4)[0]


def column_definitions(zip_path: Path) -> dict[str, str]:
    """Column -> the Census Bureau's definition, from the feature catalogue inside every TIGER zip."""
    out = {}
    for a in ET.fromstring(_member(zip_path, ".ea.iso.xml")).iterfind(".//gfc:FC_FeatureAttribute", _GFC):
        name = a.findtext("gfc:memberName/gco:LocalName", None, _GFC)
        text = a.findtext("gfc:definition/gco:CharacterString", None, _GFC)
        if name and text:
            out[name.strip()] = " ".join(text.split())
    return out
