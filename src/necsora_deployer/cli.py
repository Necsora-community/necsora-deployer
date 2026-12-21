from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import yaml
from necsora_conventions import check_application
from necsora_conventions.rules import load_catalog

from .catalog import CatalogClient, CatalogError
from .compose import UnsupportedError, build_compose, render_compose, render_env_example


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="necsora-deploy",
        description="Generate a local docker-compose.yaml from a Necsora application.yaml",
    )
    parser.add_argument("application", type=Path, help="path of application.yaml")
    parser.add_argument(
        "--catalog",
        default=os.environ.get("NECSORA_CATALOG_URL"),
        help="catalog URL (default: $NECSORA_CATALOG_URL); the token is read from "
        "$NECSORA_CATALOG_TOKEN",
    )
    parser.add_argument(
        "--components",
        type=Path,
        help="folder with <name>/component.yaml, used before the catalog",
    )
    parser.add_argument("-o", "--out", type=Path, default=Path("deploy"), help="output folder")
    args = parser.parse_args(argv)

    base = args.application.resolve().parent
    application = yaml.safe_load(args.application.read_text(encoding="utf-8"))

    known = load_catalog(args.components)
    missing = [
        e for e in application["components"] if "source" not in e and e["name"] not in known
    ]
    if missing and args.catalog:
        client = CatalogClient(args.catalog, os.environ.get("NECSORA_CATALOG_TOKEN"))
        try:
            known |= client.manifests_for(missing)
        except CatalogError as exc:
            print(f"catalog: {exc}", file=sys.stderr)
            return 1

    errors = check_application(application, base, known)
    if errors:
        print("application.yaml is not valid:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        if missing and not args.catalog:
            print("  (no --catalog given: only --components were searched)", file=sys.stderr)
        return 1

    manifests = dict(known)
    sources: dict[str, Path] = {}
    for entry in application["components"]:
        if "source" in entry:
            folder = (base / entry["source"]).resolve()
            manifest_file = folder / "component.yaml"
            manifests[entry["name"]] = yaml.safe_load(manifest_file.read_text(encoding="utf-8"))
            sources[entry["name"]] = folder

    try:
        compose = build_compose(application, manifests, sources)
    except UnsupportedError as exc:
        print(f"cannot generate: {exc}", file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "docker-compose.yaml").write_text(render_compose(compose), encoding="utf-8")
    (args.out / ".env.example").write_text(
        render_env_example(application, manifests), encoding="utf-8"
    )
    print(f"written {args.out}/docker-compose.yaml and {args.out}/.env.example")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
