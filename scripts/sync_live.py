#!/usr/bin/env python3
"""Compare or refresh the vendored OpenAPI spec and health snapshot from FilingWire.

    python3 scripts/sync_live.py           # show what differs, write nothing
    python3 scripts/sync_live.py --write   # refresh the committed snapshots
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
LIVE = "https://filings.listingrail.com"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "filingwire-schema-sync/1.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        return response.read()


def targets() -> list[tuple[pathlib.Path, str, bool]]:
    return [
        (ROOT / "openapi" / "filingwire.openapi.json", f"{LIVE}/openapi.json", True),
        (ROOT / "examples" / "health.json", f"{LIVE}/health", True),
    ]


def render(path: pathlib.Path, body: bytes, pretty: bool) -> str:
    if pretty:
        return json.dumps(json.loads(body.decode("utf-8")), indent=2, ensure_ascii=False) + "\n"
    return body.decode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="write refreshed files")
    args = parser.parse_args(argv)
    changed = 0
    for path, url, pretty in targets():
        body = fetch(url)
        fresh = render(path, body, pretty)
        current = path.read_text(encoding="utf-8") if path.is_file() else ""
        if fresh == current:
            print(f"ok      {path.relative_to(ROOT)}")
            continue
        changed += 1
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(fresh, encoding="utf-8")
            print(f"updated {path.relative_to(ROOT)}")
        else:
            print(f"stale   {path.relative_to(ROOT)}")
    if changed and not args.write:
        print(f"{changed} file(s) differ from {LIVE}; run with --write to refresh")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
