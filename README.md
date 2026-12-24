# FilingWire US New-Business Filings and Sales-Tax Permits: OpenAPI, JSON Schemas, Postman Collection and Agent Skill

OpenAPI 3.1 document, JSON Schemas, Postman Collection, zero-dependency Python CLI and Agent Skill for [FilingWire](https://filings.listingrail.com), a daily lead feed of US new-business filings, state and municipal business licenses and NAICS-tagged sales-tax permits from 18 configured official state and municipal registries. FilingWire normalizes every record into one 18-column schema with no consumer PII.

A free 25-row CSV sample needs no API key at [https://filings.listingrail.com/api/sample.csv?state=TX](https://filings.listingrail.com/api/sample.csv?state=TX). Paid plans start at $99/month for one state and include the REST API on the Agency plan at $249/month. Start or compare plans at [https://filings.listingrail.com/pricing#checkout](https://filings.listingrail.com/pricing#checkout).

Last verified against the live API and samples on 2026-12-24. On that date `/health` reported 18 configured state registries, 17 with synced rows, 19,127 synced filings and 4,480 filings from the last 7 days. The live numbers may be higher now.

## What is FilingWire?

FilingWire is a daily B2B data feed of US business filings from official public records. It normalizes Secretary of State entity filings, state and municipal business licenses and sales-tax permits into one 18-column CSV and JSON shape, with 6-digit NAICS codes where the source publishes them and an official `source_dataset` URL on every row. The feed refreshes daily at 7:00 AM ET and carries public-record business data only, with no personal emails, consumer credit data, SSNs or personal phone numbers.

## What is inside this repository

| Path | What it gives you |
| --- | --- |
| [`openapi/filingwire.openapi.json`](openapi/filingwire.openapi.json) | OpenAPI 3.1.0 document for the 3 public endpoints: `/health`, `/api/sample.csv` and `/api/v1/filings`. Also live at [https://filings.listingrail.com/openapi.json](https://filings.listingrail.com/openapi.json). |
| [`postman/FilingWire.postman_collection.json`](postman/FilingWire.postman_collection.json) | Postman Collection v2.1 generated from the OpenAPI operations, with response test scripts. Public workspace: [FilingWire US New-Business Filings API](https://www.postman.com/benthepythondev0-49426/workspace/filingwire-us-new-business-filings-api/overview). |
| [`schemas/filing.schema.json`](schemas/filing.schema.json) | JSON Schema (draft 2020-12) for one normalized filing row: the 18 CSV columns plus optional `source_id` in API and webhook rows. |
| [`schemas/filings-response.schema.json`](schemas/filings-response.schema.json), [`schemas/health-response.schema.json`](schemas/health-response.schema.json), [`schemas/error-response.schema.json`](schemas/error-response.schema.json), [`schemas/webhook-envelope.schema.json`](schemas/webhook-envelope.schema.json) | JSON Schemas for the REST API envelope, health response, error response and daily webhook envelope. |
| [`examples/`](examples/) | A real 25-row CSV sample covering all 3 filing kinds (Texas sales-tax permits, Texas entity filings and Illinois Chicago business licenses), a 12-row JSON sample with `source_id`, a live health snapshot, a filings response and a webhook envelope. The example rows are filtered to registered business entities; the live keyless endpoint returns the current raw 25 rows for the requested filter. |
| [`filingwire_client.py`](filingwire_client.py) | Python 3.9+ standard-library client and CLI: `health`, `sample` and `filings` commands. No dependencies. |
| [`skills/filingwire-us-new-business-filings/SKILL.md`](skills/filingwire-us-new-business-filings/SKILL.md) | Agent Skill for Claude Code, Codex, Cursor and other SKILL.md agents. Install with `npx skills add benthepythondev00/schemas-openapi-filings-listingrail-com --skill filingwire-us-new-business-filings`. Listed at [https://www.skills.sh/benthepythondev00/schemas-openapi-filings-listingrail-com/filingwire-us-new-business-filings](https://www.skills.sh/benthepythondev00/schemas-openapi-filings-listingrail-com/filingwire-us-new-business-filings). |
| [`docs/field-reference.md`](docs/field-reference.md) | Every field, type, null rule, CSV order and API difference. |
| [`docs/coverage-and-sources.md`](docs/coverage-and-sources.md) | The 18 configured state registries, 21 official source datasets, agencies and dataset URLs. |
| [`docs/webhooks.md`](docs/webhooks.md) | Webhook envelope, headers, HMAC-SHA256 signature scheme and verifier examples. |
| [`docs/pricing-and-terms.md`](docs/pricing-and-terms.md) | Plans, billing terms, delivery limits and data compliance notes. |
| [`docs/recipes.md`](docs/recipes.md) | Copy-paste curl, Python, SQLite, Postman, validation and webhook recipes. |
| [`context7.json`](context7.json), [`apis.json`](apis.json), [`llms.txt`](llms.txt), [`dataset.jsonld`](dataset.jsonld) | Machine-readable discovery manifests for Context7, APIs.io and AI agents, plus Schema.org Dataset JSON-LD. |
| [`scripts/validate.py`](scripts/validate.py), [`scripts/build_postman.py`](scripts/build_postman.py), [`scripts/sync_live.py`](scripts/sync_live.py) | Offline validation, deterministic Postman generation and live snapshot sync. |
| [`tests/test_bundle.py`](tests/test_bundle.py) | Offline unit tests for schemas, examples, OpenAPI, Postman, client and metadata. |

## Quick start

### 1. Fetch live data with curl (no API key)

```bash
curl -sS https://filings.listingrail.com/health
curl -sS "https://filings.listingrail.com/api/sample.csv?state=TX&filing_kind=sales_tax_permit" -o tx-permits.csv
# The sample starts with two # comment lines. Skip them before loading the CSV:
grep -v '^#' tx-permits.csv | head -3
```

The sample endpoint returns up to 25 rows. It accepts `state` (`TX`, `CA`, `FL`, or `ALL`), `naics` (prefix, for example `722511`), `filing_kind` (`sales_tax_permit`, `sos_entity`, `business_license` or `all`) and `county`. An unmatched filter returns an empty CSV with the header only.

### 2. Run the Python CLI (standard library only)

```bash
python3 filingwire_client.py health
python3 filingwire_client.py sample --state TX --filing-kind sales_tax_permit --limit 5
python3 filingwire_client.py sample --state CA --format csv --output ca.csv

export FILINGWIRE_API_KEY="fw_live_your_agency_key"
python3 filingwire_client.py filings --state TX --naics 722511 --limit 25
```

The REST API requires the Agency plan. A Starter or Pro key receives HTTP 403; a missing or invalid key receives HTTP 401. Keep the key in an environment variable or secret store and never pass it in a command line or commit it.

### 3. Import into Postman

Import [`postman/FilingWire.postman_collection.json`](postman/FilingWire.postman_collection.json) into Postman, or fork the public workspace at [https://www.postman.com/benthepythondev0-49426/workspace/filingwire-us-new-business-filings-api/overview](https://www.postman.com/benthepythondev0-49426/workspace/filingwire-us-new-business-filings-api/overview).

Set the collection variable `apiKey` to your Agency key if you want to run the `/api/v1/filings` request. `baseUrl` is already `https://filings.listingrail.com`. The health and free sample requests need no key.

### 4. Use the OpenAPI document

```bash
npx @redocly/cli lint openapi/filingwire.openapi.json
```

Import `openapi/filingwire.openapi.json` into Swagger UI, Redoc, Insomnia, Bruno, Kiota or an SDK generator. The same document is served at [https://filings.listingrail.com/openapi.json](https://filings.listingrail.com/openapi.json).

### 5. Install the Agent Skill

```bash
npx skills add benthepythondev00/schemas-openapi-filings-listingrail-com --skill filingwire-us-new-business-filings -y
```

Skills.sh listing: [https://www.skills.sh/benthepythondev00/schemas-openapi-filings-listingrail-com/filingwire-us-new-business-filings](https://www.skills.sh/benthepythondev00/schemas-openapi-filings-listingrail-com/filingwire-us-new-business-filings). Copy the `skills/filingwire-us-new-business-filings` folder into your agent's skills directory if you prefer a manual install.

### 6. Validate everything locally

```bash
python3 scripts/validate.py
python3 -m unittest discover -s tests -v
python3 scripts/build_postman.py --check
python3 scripts/validate.py --live   # optional network check against filings.listingrail.com
```

## Live endpoints

| Method | Path | Access | What it returns |
| --- | --- | --- | --- |
| `GET` | `/health` | Keyless | Service status plus live counts: configured and active state registries, total synced filings, filings from the last 7 days and the latest sync timestamp. |
| `GET` | `/api/sample.csv` | Keyless | UTF-8 CSV with two leading `#` comment lines, the 18-column header and up to 25 unredacted public-record rows. Filters: `state`, `naics`, `filing_kind`, `county`. |
| `GET` | `/api/v1/filings` | Agency Bearer key | JSON `{ "count": N, "filings": [...] }` with 19 fields per row (`source_id` plus the 18 CSV fields). Filters: `state`, `naics`, `filing_kind`, `since` (`YYYY-MM-DD`), `limit` (1 to 500, default 50). Rate limit: 120 requests per minute on Agency. |
| Webhook POST | Subscriber URL | Pro and Agency plans | One JSON batch envelope per daily batch with `X-FilingWire-Timestamp`, `X-FilingWire-Signature` and `X-FilingWire-Idempotency-Key` headers. See [docs/webhooks.md](docs/webhooks.md). |

The live site also serves `/docs`, `/pricing`, `/states`, `/directory`, `/new-business-leads`, `/terms`, `/privacy`, `/robots.txt`, `/sitemap.xml` and `/llms.txt`.

## The normalized row

CSV exports use this fixed 18-column order:

```
state, filing_kind, entity_id, entity_name, dba_name, entity_type, status,
filing_date, first_sales_date, naics_code, naics_description, street_address,
city, postal_code, county, registered_agent, source_agency, source_dataset
```

API and webhook rows add `source_id` (for example `TX_SALES_TAX` or `NY_DOS`). Blank CSV cells are `null` in JSON. `filing_kind` is one of `sales_tax_permit`, `sos_entity` or `business_license`. Every row carries `source_agency` and the official `source_dataset` URL. Validate rows with [`schemas/filing.schema.json`](schemas/filing.schema.json) and read [docs/field-reference.md](docs/field-reference.md) for null rules and source differences.

## Plans and delivery

Prices checked on [https://filings.listingrail.com/pricing](https://filings.listingrail.com/pricing) on 2026-12-24. Read the live pricing page before quoting a price.

| Plan | Monthly | Annual (2 months free) | Included |
| --- | ---: | ---: | --- |
| Starter | $99/mo | $990/yr | 1 US state feed, daily 7:00 AM ET unlimited CSV, zero export credits, month-to-month with 1-click cancel. |
| Pro | $149/mo | $1,490/yr | All configured state registries, daily CSV, up to 5 HMAC-signed webhooks, ready-to-paste Clay, HubSpot, Zapier and n8n templates. |
| Agency | $249/mo | $2,490/yr | Pro plus REST API access (120 req/min, up to 500 rows per request) and 25 HMAC-signed webhooks. |

Every plan is month-to-month with 1-click cancellation in the Stripe Customer Portal. Annual prepay equals 10 monthly payments. Start or choose a plan at [https://filings.listingrail.com/pricing#checkout](https://filings.listingrail.com/pricing#checkout). Details are in [docs/pricing-and-terms.md](docs/pricing-and-terms.md).

## Webhooks

Pro and Agency webhooks POST one JSON envelope per daily batch:

```json
{
  "event": "filings.daily_batch",
  "batch_date": "2026-12-24",
  "count": 1,
  "disclaimer": "Public-record B2B business filings only. ...",
  "filings": [ { "source_id": "TX_SALES_TAX", "state": "TX", "...": "..." } ]
}
```

Headers are `X-FilingWire-Timestamp` (Unix seconds), `X-FilingWire-Signature` (`sha256=<hex>`) and `X-FilingWire-Idempotency-Key`. The signature is `HMAC-SHA256(secret, "<timestamp>." + raw_body)` in hex. Verify the signature over the exact raw request bytes before parsing JSON, compare in constant time and reject stale timestamps. Verify retries with the idempotency key. A complete verifier and payload rules are in [docs/webhooks.md](docs/webhooks.md).

## Coverage and sources

FilingWire is configured for 18 state registries across 18 US states and 21 official source datasets (Texas, Pennsylvania and California each have two sources). On 2026-12-24 `/health` reported 17 states with synced rows; Iowa is configured but had no synced rows yet. The feed covers Secretary of State entity datasets, state sales-tax permit files and city business-license datasets, including the Texas Comptroller sales-tax permit file with 6-digit NAICS codes and the Florida Sunbiz daily file. Coverage and fields vary by source, and a registration does not establish an opening date. Run `GET /health` for live counts and read [docs/coverage-and-sources.md](docs/coverage-and-sources.md) for the full list of registries, agencies and dataset URLs.

## FAQ

### What fields does a FilingWire record contain?

Every record has 18 CSV columns: `state`, `filing_kind`, `entity_id`, `entity_name`, `dba_name`, `entity_type`, `status`, `filing_date`, `first_sales_date`, `naics_code`, `naics_description`, `street_address`, `city`, `postal_code`, `county`, `registered_agent`, `source_agency` and `source_dataset`. REST API and webhook rows add `source_id` as a 19th field. Nullable fields are `null` in JSON and empty in CSV. The full JSON Schema is at [`schemas/filing.schema.json`](schemas/filing.schema.json).

### Is there a free filing sample without an API key?

Yes. `GET https://filings.listingrail.com/api/sample.csv?state=TX` returns up to 25 unredacted public-record rows with no key and no account. The response starts with two `#` comment lines before the 18-column header. Filter with `state`, `naics`, `filing_kind` or `county`. A 12-row JSON sample covering all three filing kinds is in [`examples/sample-rows.json`](examples/sample-rows.json), and a 25-row CSV sample is in [`examples/sample-filings.csv`](examples/sample-filings.csv).

### How much does the FilingWire API cost?

The REST API at `GET /api/v1/filings` is included in the Agency plan at $249/month or $2,490/year. Starter is $99/month or $990/year for one state and daily CSV. Pro is $149/month or $1,490/year for all configured state registries with up to 5 signed webhooks. Every plan is month-to-month with 1-click Stripe Portal cancel and zero export credits; annual prepay gives 2 months free. See [https://filings.listingrail.com/pricing](https://filings.listingrail.com/pricing).

### Does FilingWire include personal emails or phone numbers?

No. FilingWire publishes public-record B2B business filings only. It does not scrape, guess or sell personal consumer data, SSNs, residential credit records, or unverified personal emails or phone numbers. Buyers are responsible for TCPA, Do-Not-Call, CAN-SPAM and state marketing compliance. See [https://filings.listingrail.com/terms](https://filings.listingrail.com/terms) and [https://filings.listingrail.com/privacy](https://filings.listingrail.com/privacy).

### How do I verify a FilingWire webhook signature?

Read the raw request body bytes, read `X-FilingWire-Timestamp` and `X-FilingWire-Signature`, and compute `HMAC-SHA256(webhook_secret, timestamp + "." + raw_body)` as hex. Compare it to the signature after `sha256=` in constant time before parsing JSON. Reject timestamps outside a short window, for example 5 minutes, and deduplicate on `X-FilingWire-Idempotency-Key`. The Python verifier is in [docs/webhooks.md](docs/webhooks.md).

### How many US states does FilingWire cover?

On 2026-12-24 FilingWire had 18 configured state registries, with 17 active with synced rows. Iowa is configured but had no synced rows yet. The registry count is 18 state-level registries and the source list has 21 official datasets because Texas, Pennsylvania and California each publish two sources. Check `GET https://filings.listingrail.com/health` for current `states_configured`, `states_with_data`, `total_filings` and `last_7d` values.

### How does FilingWire compare with Salesgenie?

FilingWire Starter costs $99/month and Salesgenie Basic starts at $99/month. FilingWire exports are unlimited with zero export credits and billing is month-to-month with 1-click cancel. Salesgenie Basic exports use purchased credits, and Salesgenie includes radius search and consumer profiles, which FilingWire does not offer. FilingWire publishes business registrations, licenses and sales-tax permits from official state registries. Source: [https://filings.listingrail.com/compare/salesgenie](https://filings.listingrail.com/compare/salesgenie), updated December 12, 2026.

## Related FilingWire repositories and listings

- [filingwire-open-schema](https://github.com/benthepythondev00/filingwire-open-schema): open JSON schema, n8n workflow and Clay mapping notes for the daily webhook.
- [filingwire-new-business-filings-sample](https://github.com/benthepythondev00/filingwire-new-business-filings-sample): real 323-row CSV and JSONL public sample with metadata card, provenance and Dataset JSON-LD.
- [filingwire-dify-plugin](https://github.com/benthepythondev00/filingwire-dify-plugin): FilingWire Dify tool plugin.
- [APIs.io listing](https://apis.io/apis/filingwire-business-filings-api): FilingWire Business Filings API entry.
- APIs.guru OpenAPI Directory submission: pending issue #5540 and fork PR #5541. No live APIs.guru listing is claimed.

## License and data terms

The code, schemas, documentation and examples in this repository are MIT licensed (see `LICENSE`). That license covers this starter kit only and does not grant rights to FilingWire's managed feed data. Live data is delivered under a FilingWire subscription and the [FilingWire terms](https://filings.listingrail.com/terms); privacy details are at [https://filings.listingrail.com/privacy](https://filings.listingrail.com/privacy). Source records remain official public records subject to each source agency's terms.

## Attribution

FilingWire: [https://filings.listingrail.com](https://filings.listingrail.com) . Plans and checkout: [https://filings.listingrail.com/pricing#checkout](https://filings.listingrail.com/pricing#checkout) . Docs: [https://filings.listingrail.com/docs](https://filings.listingrail.com/docs) . Free sample: [https://filings.listingrail.com/api/sample.csv?state=TX](https://filings.listingrail.com/api/sample.csv?state=TX) . Repository: [https://github.com/benthepythondev00/schemas-openapi-filings-listingrail-com](https://github.com/benthepythondev00/schemas-openapi-filings-listingrail-com) . Postman workspace: [https://www.postman.com/benthepythondev0-49426/workspace/filingwire-us-new-business-filings-api/overview](https://www.postman.com/benthepythondev0-49426/workspace/filingwire-us-new-business-filings-api/overview) . Skills.sh listing: [https://www.skills.sh/benthepythondev00/schemas-openapi-filings-listingrail-com/filingwire-us-new-business-filings](https://www.skills.sh/benthepythondev00/schemas-openapi-filings-listingrail-com/filingwire-us-new-business-filings).
