"""A dataset is one function: its name, its docstring, and the files it returns. Everything else is shared."""

from __future__ import annotations

import inspect
import re
import typing
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from tiger_parquet.sources import Files


@dataclass(frozen=True)
class Dataset:
    name: str
    title: str
    description: str
    id: str  # the column that identifies a row
    source: type
    pick: Callable[[Any], Files]
    columns: dict[str, str] = field(default_factory=dict)  # definitions the source lacks

    @property
    def product(self) -> str:
        return self.source.product

    def files(self, year: int) -> Files:
        return self.pick(self.source(year))

    def data_key(self, year: int) -> str:
        return f"{self.product}/geoparquet/year={year}/layer={self.name}/{self.name}.parquet"

    def metadata_key(self, year: int) -> str:
        return f"metadata/{self.product}/year={year}/{self.name}.json"


DATASETS: dict[str, Dataset] = {}


def dataset(
    *, title: str, id: str, columns: dict[str, str] | None = None, registry: dict[str, Dataset] = DATASETS
):
    """Register a function as a dataset. Its one parameter's type says which source it reads."""

    def register(fn: Callable[[Any], Files]) -> Callable[[Any], Files]:
        name = fn.__name__
        params = list(inspect.signature(fn).parameters)
        source = typing.get_type_hints(fn).get(params[0]) if len(params) == 1 else None
        if not hasattr(source, "product"):
            raise TypeError(
                f"{name}: needs one parameter typed with its source, e.g. def {name}(tiger: Tiger)"
            )
        if not fn.__doc__:
            raise TypeError(f"{name}: needs a docstring; it is the description in the docs")
        if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
            raise ValueError(f"{name}: dataset names are lower_snake_case")
        if name in registry:
            raise ValueError(f"{name} is already defined")
        registry[name] = Dataset(name, title, inspect.cleandoc(fn.__doc__), id, source, fn, columns or {})
        return fn

    return register


import tiger_parquet.datasets  # noqa: F401  (fills DATASETS)
