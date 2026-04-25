#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "evaluation/aws-reference-diagrams/manifest.json"


def download(url, target, force=False):
    if target.exists() and not force:
        return "exists"

    target.parent.mkdir(parents=True, exist_ok=True)
    request = Request(url, headers={"User-Agent": "architecture-to-cloudformation-eval"})
    with urlopen(request, timeout=60) as response:
        target.write_bytes(response.read())
    return "downloaded"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    manifest_path = args.manifest.resolve()
    manifest_root = manifest_path.parent
    manifest = json.loads(manifest_path.read_text())

    for diagram in manifest["diagrams"]:
        target = manifest_root / diagram["file"]
        status = download(diagram["source_url"], target, force=args.force)
        print(f"{status}: {diagram['id']} -> {target}", flush=True)


if __name__ == "__main__":
    main()
