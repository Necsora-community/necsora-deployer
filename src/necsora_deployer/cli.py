from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml
from necsora_conventions import check_application
from necsora_conventions.rules import load_catalog

from .compose import UnsupportedError, build_compose, render_compose, render_env_example


def load_manifests(application: dict, base: Path, components_dir: Path | None):
    """Manifests by component name, and the folders of components with a local source."""
    catalog = load_catalog(components_dir)
    manifests = dict(catalog)
    sources: dict[str, Path] = {}
    for entry in application["components"]:
        if "source" in entry:
            folder = (base / entry["source"]).resolve()
            manifests[entry["name"]] = yaml.safe_load(
                (folder / "component.yaml").read_text(encoding="utf-8")
            )
            sources[entry["name"]] = folder
    return catalog, manifests, sources


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="necsora-deploy",
        description="Generate a local docker-compose.yaml from a Necsora application.yaml",
    )
    parser.add_argument("application", type=Path, help="path of application.yaml")
    parser.add_argument(
        "--components",
        type=Path,
        help="folder with <name>/component.yaml for components taken from the catalog",
    )
    parser.add_argument("-o", "--out", type=Path, default=Path("deploy"), help="output folder")
    args = parser.parse_args(argv)

    base = args.application.resolve().parent
    document = yaml.safe_load(args.application.read_text(encoding="utf-8"))
    errors = check_application(document, base, load_catalog(args.components))
    if errors:
        print("application.yaml is not valid:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    _, manifests, sources = load_manifests(document, base, args.components)
    try:
        compose = build_compose(document, manifests, sources)
    except UnsupportedError as exc:
        print(f"cannot generate: {exc}", file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "docker-compose.yaml").write_text(render_compose(compose), encoding="utf-8")
    secrets = render_env_example(document, manifests)
    (args.out / ".env.example").write_text(secrets, encoding="utf-8")
    print(f"written {args.out}/docker-compose.yaml and {args.out}/.env.example")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
