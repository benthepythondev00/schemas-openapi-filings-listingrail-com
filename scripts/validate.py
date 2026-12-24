#!/usr/bin/env python3
"""Validate the FilingWire schemas, examples, OpenAPI spec, Postman collection and metadata.

Uses only the Python standard library. Run from anywhere:

    python3 scripts/validate.py
    python3 scripts/validate.py --live
    python3 scripts/validate.py --rows examples/sample-rows.json
    python3 scripts/validate.py --csv examples/sample-tx-sales-tax-permit.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "schemas"
EXAMPLES = ROOT / "examples"
LIVE = "https://filings.listingrail.com"
REPO_URL = "https://github.com/benthepythondev00/schemas-openapi-filings-listingrail-com"
LICENSE_URL = "https://filings.listingrail.com/terms"
CSV_COLUMNS = [
    "state",
    "filing_kind",
    "entity_id",
    "entity_name",
    "dba_name",
    "entity_type",
    "status",
    "filing_date",
    "first_sales_date",
    "naics_code",
    "naics_description",
    "street_address",
    "city",
    "postal_code",
    "county",
    "registered_agent",
    "source_agency",
    "source_dataset",
]
API_FIELDS = ["source_id", *CSV_COLUMNS]
SAMPLE_CSVS = {"sample-filings.csv": 25}
UI_SUFFIXES = {".html", ".htm", ".css", ".scss", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".woff", ".woff2"}


def type_ok(value, expected: str) -> bool:
    if expected == "null":
        return value is None
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "string":
        return isinstance(value, str)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    return True


def resolve_ref(ref: str, root_schema: dict, cache: dict[str, dict]) -> tuple[dict, dict]:
    if ref.startswith("#/"):
        node = root_schema
        for part in ref[2:].split("/"):
            node = node[part.replace("~1", "/").replace("~0", "~")]
        return node, root_schema
    path = SCHEMAS / ref
    if ref not in cache:
        cache[ref] = json.loads(path.read_text(encoding="utf-8"))
    return cache[ref], cache[ref]


def validate(
    instance,
    schema: dict,
    root_schema: dict,
    path: str = "$",
    cache: dict[str, dict] | None = None,
) -> list[str]:
    cache = cache if cache is not None else {}
    errors: list[str] = []
    if "$ref" in schema:
        target, target_root = resolve_ref(schema["$ref"], root_schema, cache)
        return validate(instance, target, target_root, path, cache)
    expected = schema.get("type")
    if expected is not None:
        types = expected if isinstance(expected, list) else [expected]
        if not any(type_ok(instance, t) for t in types):
            return [f"{path}: expected {'|'.join(types)}, got {type(instance).__name__}"]
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: {instance!r} not in {schema['enum']!r}")
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: shorter than {schema['minLength']}")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{path}: longer than {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errors.append(f"{path}: does not match {schema['pattern']}")
        if schema.get("format") == "date" and not re.match(r"^\d{4}-\d{2}-\d{2}$", instance):
            errors.append(f"{path}: not an ISO date")
        if schema.get("format") == "date-time" and not re.match(
            r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})?)?$", instance
        ):
            errors.append(f"{path}: not an ISO date/time")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{path}: above maximum {schema['maximum']}")
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: fewer than {schema['minItems']} items")
        if "items" in schema:
            for index, item in enumerate(instance):
                errors.extend(validate(item, schema["items"], root_schema, f"{path}[{index}]", cache))
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{path}: missing required key {key!r}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in props:
                    errors.append(f"{path}: unexpected key {key!r}")
        for key, value in instance.items():
            if key in props:
                errors.extend(validate(value, props[key], root_schema, f"{path}.{key}", cache))
    return errors


def load_schema(name: str) -> dict:
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


def csv_to_row(header: list[str], values: list[str], schema: dict) -> dict:
    row = {}
    for key, raw in zip(header, values):
        spec = schema["properties"][key]
        expected = spec.get("type")
        types = expected if isinstance(expected, list) else [expected]
        if raw == "" and "null" in types:
            row[key] = None
        else:
            row[key] = raw
    return row


def parse_csv_text(text: str) -> list[list[str]]:
    return [row for row in csv.reader(text.splitlines()) if not (row and row[0].startswith("#"))]


def load_csv_rows(path: pathlib.Path, schema: dict) -> tuple[list[dict], list[str]]:
    errors: list[str] = []
    rows = parse_csv_text(path.read_text(encoding="utf-8"))
    if not rows:
        return [], [f"{path.name}: empty CSV"]
    header = rows[0]
    if header != schema["x-csv-header"]:
        errors.append(f"{path.name}: CSV header does not match x-csv-header")
        return [], errors
    output: list[dict] = []
    for index, values in enumerate(rows[1:], start=2):
        if len(values) != len(header):
            errors.append(f"{path.name}: row {index} has {len(values)} columns")
            continue
        row = csv_to_row(header, values, schema)
        errors.extend(f"{path.name}: row {index}: {e}" for e in validate(row, schema, schema))
        output.append(row)
    return output, errors


def check_schemas_and_examples() -> list[str]:
    errors: list[str] = []
    filing = load_schema("filing.schema.json")
    if filing.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        errors.append("filing.schema.json: not JSON Schema draft 2020-12")
    if filing.get("x-csv-header") != CSV_COLUMNS:
        errors.append("filing.schema.json: x-csv-header is not the 18 FilingWire CSV columns")
    if set(filing.get("required", [])) != set(CSV_COLUMNS):
        errors.append("filing.schema.json: required fields do not match the 18 CSV columns")
    if set(filing.get("properties", {})) != set(API_FIELDS):
        errors.append("filing.schema.json: properties do not match the 18 CSV columns plus source_id")
    if filing.get("additionalProperties") is not False:
        errors.append("filing.schema.json: additionalProperties must be false")

    for path in sorted(SCHEMAS.glob("*.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        if not str(schema.get("$schema", "")).startswith("https://json-schema.org/draft/2020-12/"):
            errors.append(f"schemas/{path.name}: not draft 2020-12")
        if not schema.get("title"):
            errors.append(f"schemas/{path.name}: missing title")

    for name, expected_rows in SAMPLE_CSVS.items():
        path = EXAMPLES / name
        rows, row_errors = load_csv_rows(path, filing)
        errors.extend(row_errors)
        if len(rows) != expected_rows:
            errors.append(f"{name}: expected {expected_rows} data rows, got {len(rows)}")

    sample_rows = json.loads((EXAMPLES / "sample-rows.json").read_text(encoding="utf-8"))
    if not isinstance(sample_rows, list) or len(sample_rows) < 12:
        errors.append("sample-rows.json: expected a list of at least 12 real rows")
    else:
        kinds = {row.get("filing_kind") for row in sample_rows}
        if kinds != {"sales_tax_permit", "sos_entity", "business_license"}:
            errors.append(f"sample-rows.json: expected all 3 filing kinds, got {sorted(k for k in kinds if k)}")
        for index, row in enumerate(sample_rows):
            errors.extend(f"sample-rows.json[{index}]: {e}" for e in validate(row, filing, filing))
        if not all(row.get("source_id") for row in sample_rows):
            errors.append("sample-rows.json: every API-shaped example row should include source_id")

    health = json.loads((EXAMPLES / "health.json").read_text(encoding="utf-8"))
    health_schema = load_schema("health-response.schema.json")
    errors.extend(f"health.json: {e}" for e in validate(health, health_schema, health_schema))

    response = json.loads((EXAMPLES / "filings-response.json").read_text(encoding="utf-8"))
    response_schema = load_schema("filings-response.schema.json")
    errors.extend(f"filings-response.json: {e}" for e in validate(response, response_schema, response_schema))
    if response.get("count") != len(response.get("filings", [])):
        errors.append("filings-response.json: count does not match len(filings)")

    envelope = json.loads((EXAMPLES / "webhook-envelope.json").read_text(encoding="utf-8"))
    webhook_schema = load_schema("webhook-envelope.schema.json")
    errors.extend(f"webhook-envelope.json: {e}" for e in validate(envelope, webhook_schema, webhook_schema))
    if envelope.get("count") != len(envelope.get("filings", [])):
        errors.append("webhook-envelope.json: count does not match len(filings)")
    if envelope.get("event") != "filings.daily_batch":
        errors.append("webhook-envelope.json: event must be filings.daily_batch")
    if "TCPA" not in str(envelope.get("disclaimer", "")):
        errors.append("webhook-envelope.json: disclaimer should carry the TCPA/DNC/CAN-SPAM notice")

    spec = json.loads((ROOT / "openapi" / "filingwire.openapi.json").read_text(encoding="utf-8"))
    components = spec.get("components", {}).get("schemas", {})
    if set(components.get("FilingRecord", {}).get("properties", {})) != set(API_FIELDS):
        errors.append("openapi: FilingRecord properties do not match the 18 CSV columns plus source_id")
    for openapi_name, schema_name in (
        ("HealthResponse", "health-response.schema.json"),
        ("FilingsResponse", "filings-response.schema.json"),
        ("ErrorResponse", "error-response.schema.json"),
    ):
        remote = components.get(openapi_name, {})
        local = load_schema(schema_name)
        if set(remote.get("properties", {})) != set(local.get("properties", {})):
            errors.append(f"openapi: {openapi_name} properties differ from {schema_name}")
        if set(remote.get("required", [])) != set(local.get("required", [])):
            errors.append(f"openapi: {openapi_name} required fields differ from {schema_name}")
    return errors


def check_openapi_and_postman() -> tuple[list[str], int]:
    errors: list[str] = []
    spec = json.loads((ROOT / "openapi" / "filingwire.openapi.json").read_text(encoding="utf-8"))
    if not str(spec.get("openapi", "")).startswith("3."):
        errors.append("openapi: version is not 3.x")
    info = spec.get("info", {})
    for key in ("title", "version", "description"):
        if not info.get(key):
            errors.append(f"openapi: missing info.{key}")
    if not spec.get("servers") or not spec.get("paths"):
        errors.append("openapi: missing servers or paths")

    def check_refs(node, where="$"):
        if isinstance(node, dict):
            if "$ref" in node and node["$ref"].startswith("#/"):
                target = spec
                try:
                    for part in node["$ref"][2:].split("/"):
                        target = target[part.replace("~1", "/").replace("~0", "~")]
                except (KeyError, TypeError):
                    errors.append(f"openapi: unresolved local ref {node['$ref']} at {where}")
            for key, value in node.items():
                check_refs(value, f"{where}.{key}")
        elif isinstance(node, list):
            for index, value in enumerate(node):
                check_refs(value, f"{where}[{index}]")

    check_refs(spec)
    operations = {
        (method.lower(), path)
        for path, item in spec.get("paths", {}).items()
        for method, operation in item.items()
        if method.lower() in {"get", "post", "put", "patch", "delete"}
    }
    expected_operations = {("get", "/health"), ("get", "/api/sample.csv"), ("get", "/api/v1/filings")}
    if operations != expected_operations:
        errors.append(f"openapi: expected 3 public operations, got {sorted(operations)}")
    for path, item in spec.get("paths", {}).items():
        for method, operation in item.items():
            if method.lower() in {"get", "post", "put", "patch", "delete"}:
                if not operation.get("responses"):
                    errors.append(f"openapi: {method.upper()} {path} has no responses")

    postman_path = ROOT / "postman" / "FilingWire.postman_collection.json"
    collection = json.loads(postman_path.read_text(encoding="utf-8"))
    if collection.get("info", {}).get("schema") != "https://schema.getpostman.com/json/collection/v2.1.0/collection.json":
        errors.append("postman: not a v2.1 collection")
    variables = {item.get("key"): item.get("value") for item in collection.get("variable", [])}
    if variables.get("baseUrl") != LIVE:
        errors.append("postman: baseUrl variable is not the live FilingWire origin")
    if not str(variables.get("apiKey", "")).startswith("fw_live_"):
        errors.append("postman: apiKey variable is not a placeholder key")
    covered = set()
    request_count = 0

    def walk(items):
        nonlocal request_count
        for item in items:
            if "item" in item:
                walk(item["item"])
                continue
            request_count += 1
            request = item.get("request", {})
            method = request.get("method", "").lower()
            path = request.get("url", {}).get("path", [])
            normalized = "/" + "/".join(path)
            covered.add((method, normalized))
            if not request.get("event"):
                errors.append(f"postman: {item.get('name')} has no test script")
            if normalized == "/api/v1/filings":
                if (request.get("auth") or {}).get("type") != "bearer":
                    errors.append("postman: /api/v1/filings must use Bearer auth")
            elif (request.get("auth") or {}).get("type") != "noauth":
                errors.append(f"postman: {normalized} should be keyless (noauth)")

    walk(collection.get("item", []))
    if covered != operations:
        errors.append(f"postman: coverage {sorted(covered)} differs from OpenAPI {sorted(operations)}")
    if request_count != len(operations):
        errors.append(f"postman: expected {len(operations)} requests, got {request_count}")
    raw = postman_path.read_text(encoding="utf-8")
    if re.search(r"fw_live_[A-Za-z0-9]{16,}", raw):
        errors.append("postman: looks like a real API key is committed")
    return errors, len(operations)


def check_metadata() -> list[str]:
    errors: list[str] = []
    required = [
        "README.md",
        "LICENSE",
        "CHANGELOG.md",
        "context7.json",
        "apis.json",
        "llms.txt",
        "dataset.jsonld",
        "filingwire_client.py",
        "openapi/filingwire.openapi.json",
        "postman/FilingWire.postman_collection.json",
        "schemas/filing.schema.json",
        "schemas/health-response.schema.json",
        "schemas/error-response.schema.json",
        "schemas/filings-response.schema.json",
        "schemas/webhook-envelope.schema.json",
        "docs/field-reference.md",
        "docs/coverage-and-sources.md",
        "docs/webhooks.md",
        "docs/pricing-and-terms.md",
        "docs/recipes.md",
        "skills/filingwire-us-new-business-filings/SKILL.md",
        "examples/health.json",
        "examples/sample-rows.json",
        "examples/filings-response.json",
        "examples/webhook-envelope.json",
        "examples/sample-filings.csv",
        "scripts/validate.py",
        "scripts/build_postman.py",
        "scripts/sync_live.py",
        "tests/test_bundle.py",
    ]
    for name in required:
        if not (ROOT / name).is_file():
            errors.append(f"missing {name}")

    context7 = json.loads((ROOT / "context7.json").read_text(encoding="utf-8"))
    if len(context7.get("projectTitle", "")) > 100:
        errors.append("context7: projectTitle over 100 characters")
    if len(context7.get("description", "")) > 500:
        errors.append("context7: description over 500 characters")
    if len(context7.get("rules", [])) < 8:
        errors.append("context7: expected at least 8 rules")
    if context7.get("$schema") != "https://context7.com/schema/context7.json":
        errors.append("context7: wrong $schema URL")
    for folder in context7.get("folders", []):
        if not (ROOT / folder).is_dir():
            errors.append(f"context7: folder {folder} does not exist")
    for folder in context7.get("excludeFolders", []):
        if not (ROOT / folder).is_dir():
            errors.append(f"context7: excluded folder {folder} does not exist")
    for name in context7.get("excludeFiles", []):
        if not (ROOT / name).is_file():
            errors.append(f"context7: excluded file {name} does not exist")

    apis = json.loads((ROOT / "apis.json").read_text(encoding="utf-8"))
    if not apis.get("apis") or not apis.get("aid") or not apis.get("name"):
        errors.append("apis.json: missing aid, name or apis")
    if not str(apis.get("url", "")).startswith("https://raw.githubusercontent.com/"):
        errors.append("apis.json: url should be the raw manifest URL")
    for api in apis.get("apis", []):
        if api.get("humanURL") != LIVE:
            errors.append("apis.json: humanURL should point to https://filings.listingrail.com")
        if api.get("baseURL") != LIVE:
            errors.append("apis.json: baseURL should be https://filings.listingrail.com")
        types = {prop.get("type") for prop in api.get("properties", [])}
        for expected in (
            "OpenAPI",
            "PostmanCollection",
            "PostmanWorkspace",
            "Documentation",
            "Schemas",
            "Pricing",
            "Samples",
        ):
            if expected not in types:
                errors.append(f"apis.json: missing property {expected}")
        for prop in api.get("properties", []):
            if not str(prop.get("url", "")).startswith("https://"):
                errors.append(f"apis.json: property {prop.get('type')} url is not https")

    dataset = json.loads((ROOT / "dataset.jsonld").read_text(encoding="utf-8"))
    if dataset.get("@context") != "https://schema.org" or dataset.get("@type") != "Dataset":
        errors.append("dataset.jsonld: must be Schema.org Dataset JSON-LD")
    for key in ("name", "description", "url", "license", "creator", "distribution"):
        if not dataset.get(key):
            errors.append(f"dataset.jsonld: missing {key}")
    if len(dataset.get("distribution", [])) < 2:
        errors.append("dataset.jsonld: expected at least 2 distribution entries")

    markdown_files = [ROOT / "README.md", ROOT / "llms.txt", ROOT / "CHANGELOG.md"]
    markdown_files += sorted((ROOT / "docs").glob("*.md"))
    skill_path = ROOT / "skills" / "filingwire-us-new-business-filings" / "SKILL.md"
    markdown_files.append(skill_path)
    for path in markdown_files:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if "\u2014" in text or "\u2013" in text:
            errors.append(f"{path.relative_to(ROOT)}: contains an em dash or en dash")

    skill = skill_path.read_text(encoding="utf-8") if skill_path.is_file() else ""
    frontmatter = skill.split("---", 2)[1] if skill.startswith("---") and skill.count("---") >= 2 else ""
    for key in ("name: filingwire-us-new-business-filings", "description:", "license:"):
        if key not in frontmatter:
            errors.append(f"SKILL.md: frontmatter missing {key}")
    if "](../" in skill or "`../" in skill:
        errors.append("SKILL.md: relative parent paths are not allowed")
    if "## Files in this repository" not in skill:
        errors.append("SKILL.md: missing Files in this repository section")
    else:
        section = skill.split("## Files in this repository", 1)[1].split("## ", 1)[0]
        checked = 0
        for line in section.splitlines():
            if "| `" not in line:
                continue
            path = line.split("`", 2)[1]
            if path.startswith("http"):
                continue
            if not (ROOT / path).is_file():
                errors.append(f"SKILL.md: listed file does not exist: {path}")
            checked += 1
        if checked < 8:
            errors.append("SKILL.md: expected at least 8 repository files in the table")

    readme = (ROOT / "README.md").read_text(encoding="utf-8") if (ROOT / "README.md").is_file() else ""
    for needle in (
        LIVE,
        f"{LIVE}/pricing",
        f"{LIVE}/pricing#checkout",
        f"{LIVE}/docs",
        f"{LIVE}/api/sample.csv?state=TX",
        f"{LIVE}/openapi.json",
        REPO_URL,
        "https://www.postman.com/benthepythondev0-49426/workspace/",
        "https://www.skills.sh/benthepythondev00/schemas-openapi-filings-listingrail-com",
    ):
        if needle not in readme:
            errors.append(f"README.md: missing link {needle}")
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8") if (ROOT / "llms.txt").is_file() else ""
    for needle in (LIVE, f"{LIVE}/pricing#checkout", f"{LIVE}/api/sample.csv?state=TX", f"{LIVE}/docs", REPO_URL):
        if needle not in llms:
            errors.append(f"llms.txt: missing {needle}")

    for path in sorted(ROOT.rglob("*")):
        if ".git" in path.parts or "__pycache__" in path.parts:
            continue
        if path.is_file() and path.suffix.lower() in UI_SUFFIXES:
            errors.append(f"non-UI scope violation: {path.relative_to(ROOT)} is a UI/web asset")
    return errors


def fetch(url: str) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers={"User-Agent": "filingwire-schema-validate/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def check_live() -> list[str]:
    errors: list[str] = []
    status, body = fetch(f"{LIVE}/openapi.json")
    if status != 200:
        errors.append(f"live OpenAPI returned HTTP {status}")
    else:
        live_spec = json.loads(body.decode("utf-8"))
        local_spec = json.loads((ROOT / "openapi" / "filingwire.openapi.json").read_text(encoding="utf-8"))
        if live_spec != local_spec:
            errors.append("live OpenAPI differs from openapi/filingwire.openapi.json (run python3 scripts/sync_live.py)")
    health_schema = load_schema("health-response.schema.json")
    status, body = fetch(f"{LIVE}/health")
    if status != 200:
        errors.append(f"live /health returned HTTP {status}")
    else:
        errors.extend(f"live health: {e}" for e in validate(json.loads(body.decode("utf-8")), health_schema, health_schema))
    filing = load_schema("filing.schema.json")
    status, body = fetch(f"{LIVE}/api/sample.csv?state=TX&filing_kind=sales_tax_permit")
    if status != 200:
        errors.append(f"live sample CSV returned HTTP {status}")
    else:
        rows = parse_csv_text(body.decode("utf-8"))
        if not rows or rows[0] != CSV_COLUMNS:
            errors.append("live sample CSV header does not match the 18 FilingWire columns")
        else:
            if len(rows) - 1 != 25:
                errors.append(f"live sample CSV expected 25 rows, got {len(rows) - 1}")
            for index, values in enumerate(rows[1:], start=2):
                if len(values) != len(CSV_COLUMNS):
                    errors.append(f"live sample CSV row {index} has {len(values)} columns")
                    continue
                row = csv_to_row(CSV_COLUMNS, values, filing)
                errors.extend(f"live sample CSV row {index}: {e}" for e in validate(row, filing, filing))
    status, body = fetch(f"{LIVE}/api/v1/filings?limit=1")
    if status != 401:
        errors.append(f"live /api/v1/filings without a key should return HTTP 401, got {status}")
    else:
        try:
            payload = json.loads(body.decode("utf-8"))
            error_schema = load_schema("error-response.schema.json")
            errors.extend(f"live 401 body: {e}" for e in validate(payload, error_schema, error_schema))
        except json.JSONDecodeError:
            errors.append("live 401 body is not JSON")
    return errors


def check_rows_file(path: pathlib.Path) -> list[str]:
    filing = load_schema("filing.schema.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data if isinstance(data, list) else data.get("filings", [data])
    errors: list[str] = []
    for index, row in enumerate(rows):
        errors.extend(f"{path.name}[{index}]: {e}" for e in validate(row, filing, filing))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--live", action="store_true", help="also compare committed artifacts with filings.listingrail.com")
    parser.add_argument("--rows", type=pathlib.Path, help="validate a JSON row, rows array or filings response")
    parser.add_argument("--csv", type=pathlib.Path, help="validate a CSV export against the filing schema")
    args = parser.parse_args(argv)
    errors = check_schemas_and_examples()
    postman_errors, operations = check_openapi_and_postman()
    errors.extend(postman_errors)
    errors.extend(check_metadata())
    if args.rows:
        errors.extend(check_rows_file(args.rows))
    if args.csv:
        _, csv_errors = load_csv_rows(args.csv, load_schema("filing.schema.json"))
        errors.extend(csv_errors)
    if args.live:
        errors.extend(check_live())
    if errors:
        for error in errors:
            print("FAIL:", error)
        return 1
    scope = "live control checks" if args.live else "metadata checks"
    print(f"OK: schemas, examples, OpenAPI ({operations} operations), Postman collection and {scope} pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
