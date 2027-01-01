"""A layer is one folder of a TIGER/Line year. What differs between layers is declared here, the rest is shared."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, field

# 50 states, DC, American Samoa, Guam, Northern Mariana Islands, Puerto Rico, U.S. Virgin Islands
STATES = frozenset(f"{n:02}" for n in range(1, 57) if n not in (3, 7, 14, 43, 52)) | {
    "60",
    "66",
    "69",
    "72",
    "78",
}
SOME = None  # the layer exists in some states only, and which ones can change


def release(year: int) -> str:
    """The Census Bureau's folder for a year, and the name of the Hugging Face dataset with its files."""
    return f"TIGER{year}"


@dataclass(frozen=True)
class Layer:
    name: str  # the Census folder, such as COUNTY
    title: str
    description: str
    key: tuple[str, ...]  # the columns to look a row up by; a few layers repeat them
    states: Collection[str] | None = STATES  # the states that must be there, when Census has a file per state
    columns: dict[str, str] = field(default_factory=dict)  # definitions the source lacks

    @property
    def metadata_key(self) -> str:
        return f"metadata/{self.name}.json"


LAYERS: dict[str, Layer] = {}


def layer(name: str, title: str, description: str, *key: str, **options) -> None:
    if name in LAYERS:
        raise ValueError(f"{name} is already defined")
    if not (title and description and key):
        raise ValueError(f"{name}: needs a title, a description and at least one key column")
    LAYERS[name] = Layer(name, title, description, key, **options)


import tiger_parquet.layers  # noqa: F401  (fills LAYERS)
