"""tiger-parquet list | coverage | build | publish | database"""

from __future__ import annotations

import argparse
import itertools
import json
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from huggingface_hub import HfApi, hf_hub_url

from tiger_parquet.check import check
from tiger_parquet.convert import build
from tiger_parquet.database import NAME, build_database
from tiger_parquet.publish import describe_file, describe_layer, is_current, merge, published, upload
from tiger_parquet.registry import LAYERS, Layer, release
from tiger_parquet.sources import Part, SourceError, download, list_folders, list_parts

BATCH_FILES = 250  # one commit per batch: few commits, and little to redo after a failure
WORKERS = 4  # files at a time; more would be impolite to the Census Bureau's server


def say(text: str) -> None:
    print(text, flush=True)


def make(layer: Layer, year: int, part: Part, expected: int, out: Path) -> tuple[Path, dict, dict] | None:
    """Build and check one file, None when a check failed."""
    parquet = out / part.key
    work = Path(tempfile.mkdtemp(prefix="tiger-parquet-"))
    try:
        zip_path = download(part.source, work)
        build(layer, zip_path, parquet)
        if problems := check(layer, zip_path, parquet):
            print(f"{part.key}: NOT publishable", *problems, sep="\n  - ", file=sys.stderr, flush=True)
            parquet.unlink()
            return None
        shared, file = describe_layer(layer, year, zip_path, parquet, expected), describe_file(part, parquet)
    finally:
        shutil.rmtree(work)
    say(f"{part.key}: {file['rows']:,} rows, {file['bytes'] / 1e6:,.1f} MB, checks passed")
    return parquet, shared, file


def run(layer: Layer, year: int, out: Path, states: list[str], repo: str | None, force: bool) -> int:
    """Build what is missing or outdated. With a repository, upload it. A failed part does not stop the others."""
    everything = list_parts(layer, year)
    todo = [p for p in everything if not states or p.area[:2] in states]
    if not todo:
        raise SourceError(f"{layer.name} {year}: no file for {', '.join(states)}")
    api = HfApi()
    meta = published(api, repo, layer) if repo else None
    if not force:
        todo = [p for p in todo if not is_current(meta, p)]
    if not todo:
        say(f"{layer.name} {year}: up to date")
        return 0

    def attempt(part: Part) -> tuple[Path, dict, dict] | None:
        try:
            return make(layer, year, part, len(everything), out)
        except SourceError as e:
            print(f"{part.key}: {e}", file=sys.stderr, flush=True)
            return None

    failed = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for batch in itertools.batched(todo, BATCH_FILES):
            made = [m for m in pool.map(attempt, batch) if m]
            failed += len(batch) - len(made)
            if not made:
                continue
            meta = merge(meta, made[0][1], [file for _, _, file in made], everything)
            if repo:
                upload(api, repo, layer, meta, {file["path"]: path for path, _, file in made})
                for path, _, _ in made:
                    path.unlink()
                say(f"{layer.name} {year}: {len(meta['files'])} of {len(everything)} published")
            else:
                path = out / layer.metadata_key
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(meta, indent=1) + "\n")
    return 1 if failed else 0


def database(owner: str, year: int) -> int:
    """Publish the database of a year, made from the metadata of its published files."""
    api, repo = HfApi(), f"{owner}/{release(year)}"
    with tempfile.TemporaryDirectory() as tmp:
        api.snapshot_download(repo, repo_type="dataset", allow_patterns="metadata/*", local_dir=tmp)
        out = Path(tmp) / NAME
        base = hf_hub_url(repo, NAME, repo_type="dataset").removesuffix(f"/{NAME}")
        count = build_database(Path(tmp) / "metadata", base, out)
        api.upload_file(
            path_or_fileobj=out,
            path_in_repo=NAME,
            repo_id=repo,
            repo_type="dataset",
            commit_message=f"Update {NAME}",
        )
    say(f"{release(year)}/{NAME}: {count} of {len(LAYERS)} layers")
    return 0


def coverage(year: int) -> int:
    """Is every layer the Census Bureau has for this year defined here, and the other way around?"""
    theirs, ours = list_folders(year), set(LAYERS)
    for name in sorted(theirs - ours):
        print(f"{name}: the Census Bureau has it for {year}, add it to layers.py", file=sys.stderr)
    for name in sorted(ours - theirs):
        print(f"{name}: not in {release(year)}", file=sys.stderr)
    say(f"{release(year)}: {len(theirs & ours)} of {len(theirs)} layers covered")
    return 0 if theirs == ours else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tiger-parquet", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="the layers, as a JSON array of names")
    p = commands.add_parser("coverage", help="compare the layers with the Census Bureau's folders")
    p.add_argument("--year", type=int, required=True)
    p = commands.add_parser("database", help=f"publish {NAME}, a view on each published layer")
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--owner", required=True, help="Hugging Face account with the dataset of each year")
    for name, text in (
        ("build", "build and check a layer"),
        ("publish", "build what changed, and upload it"),
    ):
        p = commands.add_parser(name, help=text)
        p.add_argument("layer", choices=LAYERS, metavar="LAYER")
        p.add_argument("--year", type=int, required=True)
        p.add_argument(
            "--state", action="append", default=[], help="only this state, such as 28 (repeatable)"
        )
        p.add_argument("--out", type=Path, default=Path("build"))
        if name == "publish":
            p.add_argument(
                "--owner", required=True, help="Hugging Face account with the dataset of each year"
            )
            p.add_argument("--force", action="store_true", help="rebuild what has not changed too")
    args = parser.parse_args(argv)
    if args.command == "list":
        say(json.dumps(list(LAYERS)))
        return 0
    try:
        if args.command == "coverage":
            return coverage(args.year)
        if args.command == "database":
            return database(args.owner, args.year)
        publishing = args.command == "publish"
        return run(
            LAYERS[args.layer],
            args.year,
            args.out / release(args.year),
            args.state,
            f"{args.owner}/{release(args.year)}" if publishing else None,
            publishing and args.force,
        )
    except SourceError as e:
        print(e, file=sys.stderr)
        return 1
