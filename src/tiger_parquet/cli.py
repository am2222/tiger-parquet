"""tiger-parquet list | build | publish"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

from tiger_parquet.check import check
from tiger_parquet.convert import build
from tiger_parquet.publish import describe, is_current, publish, published
from tiger_parquet.registry import DATASETS, Dataset
from tiger_parquet.sources import SourceError, SourceFile, download, list_files


def make(dataset: Dataset, year: int, files: list[SourceFile], out: Path) -> tuple[Path, dict] | None:
    """Build <out>/<name>.parquet and .json, None when a check failed."""
    parquet = out / f"{dataset.name}.parquet"
    work = Path(tempfile.mkdtemp(prefix="tiger-parquet-"))
    try:
        zips = download(files, work)
        build(dataset, zips, parquet)
        if problems := check(dataset, zips, parquet):
            print(f"{dataset.name} {year}: NOT publishable", *problems, sep="\n  - ", file=sys.stderr)
            return None
        meta = describe(dataset, year, files, zips, parquet)
    finally:
        shutil.rmtree(work)
    (out / f"{dataset.name}.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"{dataset.name} {year}: {meta['rows']:,} rows, {meta['bytes'] / 1e6:,.1f} MB, checks passed")
    return parquet, meta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tiger-parquet", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="the datasets, as a JSON array of names")
    for name, text in (("build", "build and check a dataset"), ("publish", "build it, then upload it")):
        p = commands.add_parser(name, help=text)
        p.add_argument("dataset", choices=DATASETS)
        p.add_argument("--year", type=int, required=True)
        p.add_argument("--out", type=Path, default=Path("build"))
        if name == "publish":
            p.add_argument("--bucket", required=True)
            p.add_argument(
                "--force", action="store_true", help="rebuild even when the source files have not changed"
            )
    args = parser.parse_args(argv)
    if args.command == "list":
        print(json.dumps(list(DATASETS)))
        return 0
    dataset = DATASETS[args.dataset]
    try:
        files = list_files(dataset.files(args.year))
        if (
            args.command == "publish"
            and not args.force
            and is_current(published(args.bucket, dataset, args.year), files)
        ):
            print(f"{dataset.name} {args.year}: up to date")
            return 0
        made = make(dataset, args.year, files, args.out)
    except SourceError as e:
        print(f"{dataset.name} {args.year}: {e}", file=sys.stderr)
        return 1
    if made is None:
        return 1
    if args.command == "publish":
        publish(args.bucket, dataset, args.year, *made)
        print(f"{dataset.name} {args.year}: published")
    return 0
