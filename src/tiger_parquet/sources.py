"""What the Census Bureau has for a layer, and how to get it."""

from __future__ import annotations

import http.client
import re
import struct
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

from tiger_parquet.registry import Layer, release

ROOT = "https://www2.census.gov/geo/tiger/"
FTP = "ftp://ftp2.census.gov/geo/tiger/"  # the same files
NATION = "us"
_GFC = {"gfc": "http://www.isotc211.org/2005/gfc", "gco": "http://www.isotc211.org/2005/gco"}
_HEADERS = {"User-Agent": "tiger-parquet (+https://github.com/am2222/tiger-parquet)"}


class SourceError(Exception):
    """The source does not have what a layer needs. Nothing is built from a partial source."""


@dataclass(frozen=True)
class SourceFile:
    name: str
    url: str
    modified: str  # as the directory page shows it; a new date means the file was reissued


@dataclass(frozen=True)
class Part:
    """One Census file, and where it is published."""

    area: str  # `us`, a state such as 28, or a county such as 28049
    key: str  # the path in the dataset of its year
    source: SourceFile


def parse_listing(html: str, url: str) -> list[SourceFile]:
    dates = dict(
        re.findall(r'href="([^"/]+\.zip)"(?:(?!href=).)*?(\d{4}-\d\d-\d\d \d\d:\d\d)', html, re.DOTALL)
    )
    names = set(re.findall(r'href="([^"/]+\.zip)"', html))
    if not names or names != set(dates) or not html.rstrip().lower().endswith("</html>"):
        raise SourceError(f"{url}: the page is incomplete or has changed")
    return [SourceFile(n, url + n, dates[n]) for n in sorted(names)]


def partition(area: str) -> str:
    """The FIPS codes in a Census file name, as the folders DuckDB and others read as columns."""
    if area == NATION:
        return ""
    return f"state={area[:2]}/" + (f"county={area[2:]}/" if len(area) == 5 else "")


def parts(layer: Layer, year: int, files: list[SourceFile]) -> list[Part]:
    """What to publish for a layer: one file per Census file. Anything unexpected stops the build."""
    found = [re.fullmatch(rf"tl_{year}_(us|\d\d|\d{{5}})_([a-z0-9]+)\.zip", f.name) for f in files]
    if odd := [f.name for f, m in zip(files, found, strict=True) if not m]:
        raise SourceError(f"{layer.name} {year}: unexpected files: {', '.join(odd[:5])}")
    suffixes, areas = {m[2] for m in found}, [m[1] for m in found]
    if len(suffixes) != 1 or len({len(a) if a != NATION else 0 for a in areas}) != 1:
        raise SourceError(f"{layer.name} {year}: the files do not belong together: {sorted(suffixes)}")
    states = {a[:2] for a in areas}
    if areas != [NATION] and layer.states is not None and (wrong := states ^ set(layer.states)):
        raise SourceError(f"{layer.name} {year}: missing or unexpected states: {', '.join(sorted(wrong))}")
    return [
        Part(a, f"{layer.name}/{partition(a)}{f.name.removesuffix('.zip')}.parquet", f)
        for a, f in zip(areas, files, strict=True)
    ]


def _get(url: str, tries: int, wait: float) -> bytes:
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=_HEADERS), timeout=120) as r:
                return r.read()
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError) as e:
            if attempt == tries:
                raise SourceError(f"{url}: {e}") from e
            time.sleep(wait * 2**attempt)
    raise AssertionError("unreachable")


def list_parts(layer: Layer, year: int) -> list[Part]:
    url = f"{ROOT}{release(year)}/{layer.name}/"
    return parts(layer, year, parse_listing(_get(url, 5, 2).decode("utf-8", "replace"), url))


def list_folders(year: int) -> set[str]:
    """The layers the Census Bureau has for a year."""
    html = _get(f"{ROOT}{release(year)}/", 5, 2).decode("utf-8", "replace")
    return set(re.findall(r'href="([A-Z0-9_]+)/"', html))


def download(file: SourceFile, dest: Path, wait: float = 2) -> Path:
    path = dest / file.name
    # A cut-off zip, or a web page sent instead of one, is worth another try. The website refuses a few files every
    # time ("Request Rejected"); the Census Bureau's FTP server has those.
    for attempt, url in enumerate((file.url, file.url, file.url.replace(ROOT, FTP)), 1):
        path.write_bytes(_get(url, 3, wait))
        if zipfile.is_zipfile(path):
            return path
        time.sleep(wait * 2**attempt)
    raise SourceError(f"{file.url}: Census sent something else than a zip file, try again in a few hours")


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
