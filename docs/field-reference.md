# FilingWire field reference

Every FilingWire CSV export, REST API row and webhook row uses one normalized public-record schema. The JSON Schema for a row is [`../schemas/filing.schema.json`](../schemas/filing.schema.json). CSV exports contain the 18 columns in the order below. REST API and webhook rows add `source_id` as the 19th field.

Empty CSV cells mean the source registry did not publish that value. In JSON those cells are `null`. Dates use `YYYY-MM-DD`. Every row carries `source_agency` and `source_dataset` so a record can be checked against the official government dataset.

## The 18 CSV columns and API-only source_id

| CSV # | Field | JSON type | Nullable | Meaning | Real example |
| ---: | --- | --- | --- | --- | --- |
| 1 | `state` | string | no | Two-letter US state code of the registry. | `"TX"` |
| 2 | `filing_kind` | string | no | `sales_tax_permit`, `sos_entity` or `business_license`. | `"sales_tax_permit"` |
| 3 | `entity_id` | string | no | Official Secretary of State, Comptroller or license identifier. | `"17504347927-1"` |
| 4 | `entity_name` | string | no | Legal business or entity name from the public record. | `"LONE STAR FARMERS COOPERATIVE"` |
| 5 | `dba_name` | string | yes | Trade or doing-business-as name when published. | `"MERETA CO-OP GIN CO"` |
| 6 | `entity_type` | string | no | Normalized entity or permit type. | `"Nonprofit"` |
| 7 | `status` | string | no | Registry status when published. | `"Active"` |
| 8 | `filing_date` | string (date) | yes | Filing or registration date. | `"2026-10-01"` or `null` on some permits |
| 9 | `first_sales_date` | string (date) | yes | First sales or license date when published. | `"1961-09-01"` on Texas sales-tax permits |
| 10 | `naics_code` | string | yes | 2 to 6 digit NAICS or source commodity code. | `"722511"` |
| 11 | `naics_description` | string | yes | Industry or commodity label from the source. | `"Full-Service Restaurants"` |
| 12 | `street_address` | string | yes | Business street address from the public record. | `"5610 E MOCKINGBIRD LN"` |
| 13 | `city` | string | yes | Business city. | `"DALLAS"` |
| 14 | `postal_code` | string | yes | Business postal code. | `"75206"` |
| 15 | `county` | string | yes | County name or numeric county code from the source. | `"057"` or `"Los Angeles"` |
| 16 | `registered_agent` | string | yes | Registered agent when published. | `null` on many rows |
| 17 | `source_agency` | string | no | Agency that publishes the official dataset. | `"Texas Comptroller of Public Accounts"` |
| 18 | `source_dataset` | string (URI) | no | Official government dataset URL. | `"https://data.texas.gov/dataset/Active-Sales-Tax-Permit-Holders/jrea-zgmq"` |
| API/webhook only | `source_id` | string | yes | Internal registry source key used by FilingWire. Omitted from CSV exports. | `"TX_SALES_TAX"` |

## Null rules and source differences

- `state`, `filing_kind`, `entity_id`, `entity_name`, `entity_type`, `status`, `source_agency` and `source_dataset` are required and present on every row. All other CSV fields can be `null`.
- `filing_date` can be empty while `first_sales_date` carries the permit date. Texas sales-tax permit rows from the Comptroller file commonly have `first_sales_date` and no `filing_date`.
- `naics_code` and `naics_description` are optional. A source may publish a code without a label, or a label without a code. A NAICS filter returns only rows that carry a matching code.
- `entity_type` is normalized to values such as `LLC`, `Corporation`, `Nonprofit`, `LP`, `Sole Proprietorship` or `Other`. Values reflect the source record and do not imply revenue, size or active operation.
- `status` reflects the status published by the source registry, such as `Active` or `Inactive`. Not every source publishes one.
- `county` can be a county name (for example `Los Angeles` or `Cook`) or a numeric county code from a state dataset (for example `057` or `226`).
- `registered_agent` is populated only when the source publishes it.
- A filing, license or permit does not prove that a business opened, is still operating or is buying. Verify records before using them for a contract or safety decision.

## CSV parsing rules

The keyless sample at `https://filings.listingrail.com/api/sample.csv` and subscriber CSV exports start with two comment lines that begin with `#`:

```
# FilingWire Public-Record B2B Business Filings Export
# COMPLIANCE NOTICE: Public-record B2B business filings only. ...
state,filing_kind,entity_id,entity_name,...
```

Skip lines beginning with `#` before passing the file to a CSV parser. The header is the first non-comment line and uses the 18 names and order above. Empty cells are blank in CSV and `null` when converted to JSON.

## JSON shapes

### One filing row

```json
{
  "source_id": "TX_SALES_TAX",
  "state": "TX",
  "filing_kind": "sales_tax_permit",
  "entity_id": "17504347927-1",
  "entity_name": "LONE STAR FARMERS COOPERATIVE",
  "dba_name": "MERETA CO-OP GIN CO",
  "entity_type": "Nonprofit",
  "status": "Active",
  "filing_date": null,
  "first_sales_date": "1961-09-01",
  "naics_code": "115111",
  "naics_description": null,
  "street_address": "18046 GRAND AVE",
  "city": "MERETA",
  "postal_code": "76940",
  "county": "226",
  "registered_agent": null,
  "source_agency": "Texas Comptroller of Public Accounts",
  "source_dataset": "https://data.texas.gov/dataset/Active-Sales-Tax-Permit-Holders/jrea-zgmq"
}
```

### REST API response

`GET /api/v1/filings` returns:

```json
{ "count": 1, "filings": [ { "source_id": "TX_SALES_TAX", "...": "..." } ] }
```

The schema is [`../schemas/filings-response.schema.json`](../schemas/filings-response.schema.json). `count` equals the number of rows in `filings`. The endpoint requires an Agency plan Bearer key.

### Health response

`GET /health` returns live counts:

```json
{
  "ok": true,
  "service": "FilingWire",
  "version": "1.0.0",
  "states_configured": 18,
  "states_with_data": 17,
  "total_filings": 19127,
  "last_7d": 4480,
  "latest_sync_at": "2026-12-24T11:01:13Z"
}
```

That snapshot was captured on 2026-12-24. The schema is [`../schemas/health-response.schema.json`](../schemas/health-response.schema.json).

### Error response

Error responses are `{ "error": "Missing or invalid API key." }` with HTTP 400, 401 or 403. The schema is [`../schemas/error-response.schema.json`](../schemas/error-response.schema.json).

### Webhook envelope

Pro and Agency webhook deliveries POST one `filings.daily_batch` envelope. The schema is [`../schemas/webhook-envelope.schema.json`](../schemas/webhook-envelope.schema.json) and the signature rules are in [`webhooks.md`](webhooks.md).

## Data compliance

Records are public-record B2B business filings only. FilingWire does not scrape, guess or sell personal consumer data, SSNs, residential credit records or unverified personal emails or phone numbers. The examples committed in this repository are real rows filtered to registered business entities; the live keyless endpoint returns the current raw rows for the requested filter. Buyers are responsible for TCPA, Do-Not-Call, CAN-SPAM and state marketing compliance.
