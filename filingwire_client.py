#!/usr/bin/env python3
"""Zero-dependency Python client and CLI for the FilingWire API.

Uses only the Python 3.9+ standard library:

    python3 filingwire_client.py health
    python3 filingwire_client.py sample --state TX --filing-kind sales_tax_permit --limit 5
    export FILINGWIRE_API_KEY="fw_live_..."
    python3 filingwire_client.py filings --state TX --naics 722511 --limit 25

Keyless calls: GET /health and GET /api/sample.csv (up to 25 rows).
Paid call: GET /api/v1/filings with an Agency plan Bearer key.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

DEFAULT_BASE_URL = "https://filings.listingrail.com"
USER_AGENT = "filingwire-client/1.0"
SAMPLE_ROW_LIMIT = 25
API_ROW_LIMIT = 500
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


class FilingWireError(Exception):
    """Raised when FilingWire returns a non-success HTTP status."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def _request(
    url: str,
    *,
    api_key: str | None = None,
    timeout: float = 30.0,
) -> tuple[int, str, bytes]:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            content_type = response.headers.get("Content-Type", "")
            return response.status, content_type, response.read()
    except urllib.error.HTTPError as exc:
        body = exc.read()
        message = f"HTTP {exc.code}"
        try:
            payload = json.loads(body.decode("utf-8"))
            if isinstance(payload, dict) and payload.get("error"):
                message = str(payload["error"])
        except (UnicodeDecodeError, json.JSONDecodeError):
            pass
        raise FilingWireError(exc.code, message) from exc


def health(base_url: str = DEFAULT_BASE_URL) -> dict[str, Any]:
    """Return live feed counts from GET /health (no API key)."""
    _, _, body = _request(base_url.rstrip("/") + "/health")
    return json.loads(body.decode("utf-8"))


def sample_csv(
    base_url: str = DEFAULT_BASE_URL,
    *,
    state: str = "TX",
    naics: str | None = None,
    filing_kind: str = "all",
    county: str | None = None,
) -> str:
    """Return the raw CSV text from GET /api/sample.csv (no API key)."""
    params: dict[str, str] = {"state": state or "TX"}
    if naics:
        params["naics"] = naics
    if filing_kind and filing_kind != "all":
        params["filing_kind"] = filing_kind
    if county:
        params["county"] = county
    url = base_url.rstrip("/") + "/api/sample.csv?" + urllib.parse.urlencode(params)
    _, _, body = _request(url)
    return body.decode("utf-8")


def parse_sample_csv(text: str) -> list[dict[str, Any]]:
    """Parse a FilingWire sample CSV, skipping the two leading # comment lines."""
    lines = [line for line in text.splitlines() if not line.startswith("#")]
    if not lines:
        return []
    reader = csv.DictReader(io.StringIO("\n".join(lines) + "\n"))
    rows: list[dict[str, Any]] = []
    for raw in reader:
        row = {key: (raw.get(key) if raw.get(key) not in (None, "") else None) for key in CSV_COLUMNS}
        rows.append(row)
    return rows


def sample_rows(
    base_url: str = DEFAULT_BASE_URL,
    *,
    state: str = "TX",
    naics: str | None = None,
    filing_kind: str = "all",
    county: str | None = None,
    limit: int = SAMPLE_ROW_LIMIT,
) -> dict[str, Any]:
    """Return up to 25 sample rows as a count and filings envelope."""
    if limit < 1 or limit > SAMPLE_ROW_LIMIT:
        raise ValueError(f"limit must be between 1 and {SAMPLE_ROW_LIMIT}")
    rows = parse_sample_csv(
        sample_csv(base_url, state=state, naics=naics, filing_kind=filing_kind, county=county)
    )
    trimmed = rows[:limit]
    return {"count": len(trimmed), "filings": trimmed}


def list_filings(
    api_key: str,
    base_url: str = DEFAULT_BASE_URL,
    *,
    state: str | None = None,
    naics: str | None = None,
    filing_kind: str | None = None,
    since: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    """Call GET /api/v1/filings with an Agency plan Bearer key."""
    if not api_key:
        raise ValueError("An Agency plan API key is required")
    if limit < 1 or limit > API_ROW_LIMIT:
        raise ValueError(f"limit must be between 1 and {API_ROW_LIMIT}")
    params: dict[str, str] = {"limit": str(limit)}
    if state:
        params["state"] = state
    if naics:
        params["naics"] = naics
    if filing_kind and filing_kind != "all":
        params["filing_kind"] = filing_kind
    if since:
        params["since"] = since
    url = base_url.rstrip("/") + "/api/v1/filings?" + urllib.parse.urlencode(params)
    _, _, body = _request(url, api_key=api_key)
    return json.loads(body.decode("utf-8"))


def _write_output(text: str, output: str | None) -> None:
    if output:
        with open(output, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        return
    sys.stdout.write(text)
    if not text.endswith("\n"):
        sys.stdout.write("\n")


def _csv_text(text: str, limit: int) -> str:
    lines = text.splitlines(keepends=True)
    comments = [line for line in lines if line.startswith("#")]
    rows = parse_sample_csv(text)
    trimmed = rows[:limit]
    if len(trimmed) == len(rows):
        return text
    buffer = io.StringIO()
    buffer.writelines(comments)
    writer = csv.DictWriter(buffer, fieldnames=CSV_COLUMNS)
    writer.writeheader()
    for row in trimmed:
        writer.writerow({key: (row.get(key) if row.get(key) is not None else "") for key in CSV_COLUMNS})
    return buffer.getvalue()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--base-url",
        default=os.environ.get("FILINGWIRE_BASE_URL", DEFAULT_BASE_URL),
        help="API base URL (default: %(default)s)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("health", help="call GET /health (no API key)")

    sample = sub.add_parser("sample", help="download GET /api/sample.csv (no API key)")
    sample.add_argument("--state", default="TX", help="Two-letter state code or ALL (default: TX)")
    sample.add_argument("--naics", default=None, help="NAICS code prefix, for example 722511")
    sample.add_argument("--filing-kind", default="all", choices=["all", "sales_tax_permit", "sos_entity", "business_license"])
    sample.add_argument("--county", default=None, help="County name filter")
    sample.add_argument("--limit", type=int, default=SAMPLE_ROW_LIMIT, help="Rows to print, 1 to 25 (default: 25)")
    sample.add_argument("--format", choices=["json", "csv"], default="json", help="Output format (default: json)")
    sample.add_argument("--output", default=None, help="Write output to a file")

    filings = sub.add_parser("filings", help="call GET /api/v1/filings with FILINGWIRE_API_KEY")
    filings.add_argument("--state", default=None, help="Two-letter state code or ALL")
    filings.add_argument("--naics", default=None, help="NAICS code prefix, for example 722511")
    filings.add_argument("--filing-kind", default=None, choices=["all", "sales_tax_permit", "sos_entity", "business_license"])
    filings.add_argument("--since", default=None, help="Include filings on or after YYYY-MM-DD")
    filings.add_argument("--limit", type=int, default=50, help="Rows to request, 1 to 500 (default: 50)")
    filings.add_argument("--output", default=None, help="Write JSON output to a file")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    base_url = args.base_url
    try:
        if args.command == "health":
            _write_output(json.dumps(health(base_url), indent=2), None)
            return 0
        if args.command == "sample":
            if args.limit < 1 or args.limit > SAMPLE_ROW_LIMIT:
                print(f"error: --limit must be between 1 and {SAMPLE_ROW_LIMIT}", file=sys.stderr)
                return 2
            text = sample_csv(
                base_url,
                state=args.state,
                naics=args.naics,
                filing_kind=args.filing_kind,
                county=args.county,
            )
            if args.format == "csv":
                _write_output(_csv_text(text, args.limit), args.output)
            else:
                rows = parse_sample_csv(text)[: args.limit]
                payload = {"count": len(rows), "filings": rows}
                _write_output(json.dumps(payload, indent=2, ensure_ascii=False), args.output)
            return 0
        if args.command == "filings":
            api_key = os.environ.get("FILINGWIRE_API_KEY", "").strip()
            if not api_key:
                print(
                    "error: set FILINGWIRE_API_KEY to an Agency plan key (read it from the environment, never commit it)",
                    file=sys.stderr,
                )
                return 2
            payload = list_filings(
                api_key,
                base_url,
                state=args.state,
                naics=args.naics,
                filing_kind=args.filing_kind,
                since=args.since,
                limit=args.limit,
            )
            _write_output(json.dumps(payload, indent=2, ensure_ascii=False), args.output)
            return 0
    except FilingWireError as exc:
        print(f"error: HTTP {exc.status}: {exc.message}", file=sys.stderr)
        return 2 if exc.status in (400, 401, 403) else 1
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
