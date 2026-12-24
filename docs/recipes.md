# FilingWire recipes

Short, runnable examples for the free sample, the Python CLI, the REST API, SQLite loading and validation. Run commands from the repository root.

## 1. Check live coverage

```bash
curl -sS https://filings.listingrail.com/health
```

Response fields: `ok`, `service`, `version`, `states_configured`, `states_with_data`, `total_filings`, `last_7d`, `latest_sync_at`. The schema is `schemas/health-response.schema.json`.

## 2. Download and parse the free 25-row sample

```bash
curl -sS "https://filings.listingrail.com/api/sample.csv?state=TX&filing_kind=sales_tax_permit" -o tx-permits.csv
head -4 tx-permits.csv
```

The first two lines start with `#`. Skip them before parsing:

```python
import csv

with open("tx-permits.csv", newline="", encoding="utf-8") as handle:
    rows = [row for row in csv.reader(handle) if not (row and row[0].startswith("#"))]

header = rows[0]
filings = [dict(zip(header, values)) for values in rows[1:]]
print(header[0], len(filings))  # state 25
```

Filter combinations on the live sample:

```bash
curl -sS "https://filings.listingrail.com/api/sample.csv?state=TX&naics=722511"
curl -sS "https://filings.listingrail.com/api/sample.csv?state=CA"
curl -sS "https://filings.listingrail.com/api/sample.csv?state=IL&filing_kind=business_license"
curl -sS "https://filings.listingrail.com/api/sample.csv?state=TX&county=Harris"
```

## 3. Use the zero-dependency Python CLI

```bash
python3 filingwire_client.py health
python3 filingwire_client.py sample --state TX --filing-kind sales_tax_permit --limit 5
python3 filingwire_client.py sample --state TX --naics 722511 --format json
python3 filingwire_client.py sample --state CA --format csv --limit 10 --output ca.csv
```

The `sample --format json` output is a `{ "count": N, "filings": [...] }` envelope with blank CSV cells converted to `null`. The `--limit` flag trims rows client-side to 1 to 25.

## 4. Query the Agency REST API

Read the key from the environment. Never pass it on a command line or commit it.

```bash
export FILINGWIRE_API_KEY="fw_live_your_agency_key"
curl -sS "https://filings.listingrail.com/api/v1/filings?state=TX&naics=722511&limit=25" \
  -H "Authorization: Bearer $FILINGWIRE_API_KEY"

python3 filingwire_client.py filings --state TX --filing-kind sales_tax_permit --since 2026-12-01 --limit 25
```

Response shape:

```json
{ "count": 2, "filings": [ { "source_id": "TX_SALES_TAX", "state": "TX", "...": "..." } ] }
```

The endpoint returns HTTP 401 for a missing or invalid key, HTTP 403 for a Starter or Pro key, HTTP 400 for a non-integer `limit` and HTTP 429 when rate limited. The limit range is 1 to 500.

## 5. Load the CSV into SQLite

```python
import csv
import sqlite3

COLUMNS = [
    "state", "filing_kind", "entity_id", "entity_name", "dba_name",
    "entity_type", "status", "filing_date", "first_sales_date",
    "naics_code", "naics_description", "street_address", "city",
    "postal_code", "county", "registered_agent", "source_agency",
    "source_dataset",
]

with open("tx-permits.csv", newline="", encoding="utf-8") as handle:
    rows = [row for row in csv.reader(handle) if not (row and row[0].startswith("#"))]

connection = sqlite3.connect("filingwire.sqlite3")
connection.execute(
    """
    CREATE TABLE IF NOT EXISTS filings (
        state TEXT, filing_kind TEXT, entity_id TEXT, entity_name TEXT,
        dba_name TEXT, entity_type TEXT, status TEXT, filing_date TEXT,
        first_sales_date TEXT, naics_code TEXT, naics_description TEXT,
        street_address TEXT, city TEXT, postal_code TEXT, county TEXT,
        registered_agent TEXT, source_agency TEXT, source_dataset TEXT
    )
    """
)
connection.executemany(
    f"INSERT INTO filings ({', '.join(COLUMNS)}) VALUES ({', '.join('?' for _ in COLUMNS)})",
    [row for row in rows[1:] if len(row) == len(COLUMNS)],
)
connection.commit()
print(connection.execute("SELECT COUNT(*) FROM filings").fetchone()[0])
```

## 6. Validate rows with the bundled validator

```bash
python3 scripts/validate.py
python3 scripts/validate.py --csv examples/sample-filings.csv
python3 scripts/validate.py --rows examples/sample-rows.json
python3 scripts/validate.py --rows examples/filings-response.json
```

The validator checks required keys, `additionalProperties: false`, types, enums, date patterns, NAICS patterns and URI patterns for `source_dataset`.

## 7. Verify a webhook in Python

```python
import hashlib
import hmac

def verify_filingwire(body: bytes, ts: str, sig: str, secret: str) -> bool:
    payload = ts.encode("utf-8") + b"." + body
    expected = "sha256=" + hmac.new(
        secret.encode("utf-8"), payload, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, sig.strip())
```

Keep the raw request body bytes, verify before `json.loads`, reject stale timestamps and deduplicate on `X-FilingWire-Idempotency-Key`. Full rules and a Node.js verifier are in [`webhooks.md`](webhooks.md).

## 8. Import into Postman

Import `postman/FilingWire.postman_collection.json`, or open the public workspace at [https://www.postman.com/benthepythondev0-49426/workspace/filingwire-us-new-business-filings-api/overview](https://www.postman.com/benthepythondev0-49426/workspace/filingwire-us-new-business-filings-api/overview). Set the collection variable `apiKey` to an Agency key to run the `/api/v1/filings` request. The health and sample requests need no key.

## 9. Refresh the live snapshots

```bash
python3 scripts/sync_live.py           # show differences from live OpenAPI and health
python3 scripts/sync_live.py --write   # refresh openapi/filingwire.openapi.json and examples/health.json
```
