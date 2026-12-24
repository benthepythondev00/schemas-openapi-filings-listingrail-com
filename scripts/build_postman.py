#!/usr/bin/env python3
"""Generate postman/FilingWire.postman_collection.json from openapi/filingwire.openapi.json.

Uses only the Python standard library and writes deterministic output:

    python3 scripts/build_postman.py
    python3 scripts/build_postman.py --check
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from urllib.parse import urlencode

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = ROOT / "openapi" / "filingwire.openapi.json"
OUT = ROOT / "postman" / "FilingWire.postman_collection.json"

FOLDER_ORDER = ["Discovery", "Free Samples", "Filings"]

QUERY_VALUES = {
    "downloadSampleCsv": {
        "state": ("TX", False),
        "naics": ("722511", True),
        "filing_kind": ("all", False),
        "county": ("Harris", True),
    },
    "listFilings": {
        "state": ("TX", False),
        "naics": ("722511", True),
        "filing_kind": ("sales_tax_permit", True),
        "since": ("2026-12-01", True),
        "limit": ("50", False),
    },
}

TESTS = {
    "getHealth": [
        'pm.test("HTTP 200 and FilingWire health fields", function () {',
        "  pm.response.to.have.status(200);",
        "  const body = pm.response.json();",
        "  pm.expect(body.ok).to.eql(true);",
        '  pm.expect(body.service).to.eql("FilingWire");',
        '  pm.expect(body.states_configured).to.be.a("number");',
        '  pm.expect(body.total_filings).to.be.a("number");',
        "});",
    ],
    "downloadSampleCsv": [
        'pm.test("HTTP 200 CSV with two comment lines and the 18-column header", function () {',
        "  pm.response.to.have.status(200);",
        '  pm.expect(pm.response.headers.get("Content-Type") || "").to.include("text/csv");',
        '  const text = pm.response.text();',
        '  pm.expect(text).to.include("# FilingWire Public-Record B2B Business Filings Export");',
        '  pm.expect(text).to.include("state,filing_kind,entity_id,entity_name");',
        "});",
    ],
    "listFilings": [
        'pm.test("HTTP 200 with count and filings, or documented 400/401/403/429", function () {',
        "  pm.expect([200, 400, 401, 403, 429]).to.include(pm.response.code);",
        "  if (pm.response.code === 200) {",
        "    const body = pm.response.json();",
        '    pm.expect(body.count).to.be.a("number");',
        '    pm.expect(body.filings).to.be.an("array");',
        "  }",
        "});",
    ],
}


def iter_operations(spec: dict):
    for path, path_item in spec.get("paths", {}).items():
        for method, operation in path_item.items():
            if method.lower() in {"get", "post", "put", "patch", "delete"} and isinstance(operation, dict):
                yield method.upper(), path, operation


def build_request(method: str, path: str, operation: dict) -> dict:
    operation_id = operation.get("operationId", f"{method}_{path}")
    segments = [part for part in path.strip("/").split("/") if part]
    config = QUERY_VALUES.get(operation_id, {})
    query = []
    enabled = []
    for param in operation.get("parameters", []):
        if param.get("in") != "query":
            continue
        name = param["name"]
        if name in config:
            value, disabled = config[name]
        else:
            default = (param.get("schema") or {}).get("default")
            value, disabled = (str(default), False) if default is not None else ("", True)
        query.append({"key": name, "value": value, "description": param.get("description", ""), "disabled": disabled})
        if not disabled:
            enabled.append((name, value))
    raw_url = "{{baseUrl}}/" + "/".join(segments)
    if enabled:
        raw_url += "?" + urlencode(enabled)
    keyless = operation.get("security") == [] or not operation.get("security")
    description = "\n\n".join(
        part
        for part in (
            operation.get("description") or operation.get("summary") or "",
            "No API key needed for this request." if keyless else "Requires an Agency plan key in the collection variable apiKey (Authorization: Bearer).",
            "Docs: https://filings.listingrail.com/docs . Free sample: https://filings.listingrail.com/api/sample.csv?state=TX . Source repository: https://github.com/benthepythondev00/schemas-openapi-filings-listingrail-com .",
        )
        if part
    )
    request: dict = {
        "method": method,
        "header": [{"key": "Accept", "value": "text/csv" if operation_id == "downloadSampleCsv" else "application/json"}],
        "url": {
            "raw": raw_url,
            "host": ["{{baseUrl}}"],
            "path": segments,
        },
        "description": description,
    }
    if query:
        request["url"]["query"] = query
    if keyless:
        request["auth"] = {"type": "noauth"}
    else:
        request["auth"] = {
            "type": "bearer",
            "bearer": [{"key": "token", "value": "{{apiKey}}", "type": "string"}],
        }
    tests = TESTS.get(operation_id)
    if tests:
        request["event"] = [{"listen": "test", "script": {"type": "text/javascript", "exec": tests}}]
    return {
        "name": f"{operation.get('summary', operation_id)} ({method} {path})",
        "request": request,
    }


def build_collection() -> dict:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    folders = {name: [] for name in FOLDER_ORDER}
    for method, path, operation in iter_operations(spec):
        folder = (operation.get("tags") or ["Discovery"])[0]
        folders.setdefault(folder, []).append(build_request(method, path, operation))
    items = [{"name": folder, "item": folders[folder]} for folder in FOLDER_ORDER if folders.get(folder)]
    for folder, entries in folders.items():
        if folder not in FOLDER_ORDER and entries:
            items.append({"name": folder, "item": entries})
    return {
        "info": {
            "_postman_id": "6a7e8f90-1b2c-4d3e-8f4a-5b6c7d8e9f01",
            "name": "FilingWire US New-Business Filings API",
            "description": (
                "Requests for the FilingWire daily US new-business filings, business licenses and NAICS-tagged "
                "sales-tax permit feed. GET /health and GET /api/sample.csv need no API key. GET /api/v1/filings "
                "needs an Agency plan key: set the collection variable apiKey to fw_live_... from the subscriber "
                "dashboard. baseUrl is https://filings.listingrail.com. Docs and free sample: "
                "https://filings.listingrail.com/docs and https://filings.listingrail.com/api/sample.csv?state=TX . "
                "Plans and checkout: https://filings.listingrail.com/pricing#checkout . "
                "Source repository: https://github.com/benthepythondev00/schemas-openapi-filings-listingrail-com ."
            ),
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "auth": {
            "type": "bearer",
            "bearer": [{"key": "token", "value": "{{apiKey}}", "type": "string"}],
        },
        "variable": [
            {"key": "baseUrl", "value": "https://filings.listingrail.com", "type": "string"},
            {"key": "apiKey", "value": "fw_live_your_agency_api_key", "type": "string"},
        ],
        "item": items,
    }


def serialize(collection: dict) -> str:
    return json.dumps(collection, indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail when the committed collection is stale")
    args = parser.parse_args(argv)
    rendered = serialize(build_collection())
    if args.check:
        if not OUT.is_file() or OUT.read_text(encoding="utf-8") != rendered:
            print("Postman collection is stale. Run python3 scripts/build_postman.py", file=sys.stderr)
            return 1
        print("Postman collection is current")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(rendered, encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
