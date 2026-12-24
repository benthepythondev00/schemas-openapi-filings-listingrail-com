# FilingWire plans, delivery and data terms

Prices and terms were checked on 2026-12-24 at [https://filings.listingrail.com/pricing](https://filings.listingrail.com/pricing). Read the live pricing page before quoting or comparing prices. Start or choose a plan at [https://filings.listingrail.com/pricing#checkout](https://filings.listingrail.com/pricing#checkout).

## Plans

| Plan | Monthly | Annual (2 months free) | Annual savings | Included |
| --- | ---: | ---: | ---: | --- |
| Starter | $99/mo | $990/yr | $198 | 1 US state feed (including Texas NAICS sales-tax permits), unlimited daily CSV exports, zero export credits, filters by 6-digit NAICS, entity type, county or city. |
| Pro | $149/mo | $1,490/yr | $298 | All configured state registries, unlimited daily CSV plus up to 5 HMAC-signed JSON webhooks, Clay, HubSpot, Zapier and n8n templates. |
| Agency | $249/mo | $2,490/yr | $498 | Pro plus REST API access at 120 requests per minute, 25 HMAC-signed webhooks and unlimited historical lookback CSV exports. |

Every plan is month-to-month with 1-click cancellation in the Stripe Customer Portal. Annual prepay equals 10 monthly payments (2 months free). There are zero export credits: CSV and webhook rows are not metered per row. See the live page for the current checkout flow and any promotional terms.

## Delivery

- Daily feed refresh and delivery at 7:00 AM ET.
- Starter: daily CSV by email for one chosen state.
- Pro: daily CSV by email for all configured states plus HMAC-signed webhook POSTs to up to 5 HTTPS URLs.
- Agency: Pro delivery plus REST API access with an Agency Bearer key and up to 25 webhook URLs.
- Free 25-row CSV sample: `GET https://filings.listingrail.com/api/sample.csv` with no key and no card.

## REST API limits

| Item | Value |
| --- | --- |
| Endpoint | `GET https://filings.listingrail.com/api/v1/filings` |
| Authentication | `Authorization: Bearer fw_live_...` from an Agency plan key |
| Filters | `state`, `naics`, `filing_kind`, `since` (`YYYY-MM-DD`), `limit` |
| `limit` | Integer from 1 to 500, default 50 |
| Rate limit | 120 requests per minute on the Agency plan |
| Response | `{ "count": N, "filings": [...] }`, 19 fields per row including `source_id` |
| Missing or invalid key | HTTP 401 `{ "error": "Missing or invalid API key." }` |
| Starter or Pro key | HTTP 403 `{ "error": "REST API access requires the Agency plan." }` |
| Non-integer `limit` | HTTP 400 `{ "error": "limit must be an integer." }` |
| Rate limited | HTTP 429 |

## Free sample limits

- `GET https://filings.listingrail.com/api/sample.csv` returns up to 25 rows.
- The response starts with two `#` comment lines followed by the 18-column header.
- Query parameters: `state` (two-letter code or `ALL`, default `TX`), `naics` (prefix), `filing_kind` (`sales_tax_permit`, `sos_entity`, `business_license` or `all`) and `county` (case-insensitive name).
- No API key, account or card is required. Unknown filters return an empty CSV with the header only.
- `GET https://filings.listingrail.com/health` returns live counts with no key.

## Coverage snapshot

On 2026-12-24 `/health` reported 18 configured state registries, 17 with synced rows, 19,127 synced filings and 4,480 filings from the last 7 days. Iowa is configured but had no synced rows on that date. Read `GET /health` for live numbers and [`coverage-and-sources.md`](coverage-and-sources.md) for the registry list.

## Data compliance and terms

- **Public-record B2B business filings only.** FilingWire publishes US business registrations, business licenses and sales-tax permits from official state and municipal open-data registries. It does not scrape, guess or sell personal consumer data, SSNs, residential credit records, or unverified personal emails or phone numbers.
- **No personal consumer profiles.** Records are business filings, not consumer profiles. The feed excludes personal emails and phone numbers. Some public license datasets contain individual licensee names as published by the agency; verify a record before using it and keep your use consistent with applicable law.
- **Buyer responsibility.** Buyers are solely responsible for TCPA, Do-Not-Call (DNC), CAN-SPAM and state marketing compliance when using the feed for outreach.
- **No guarantee of status or intent.** A filing, license or permit does not prove that a business opened, is operating, has revenue or is buying. Coverage and fields vary by source, and missing source values are null rather than guessed.
- **License.** The code, schemas, documentation and examples in this repository are MIT licensed (see `LICENSE`). That license covers this kit only. It does not grant rights to FilingWire's managed feed data. Subscriptions and live data are governed by the [FilingWire terms](https://filings.listingrail.com/terms).
- **Privacy.** See [https://filings.listingrail.com/privacy](https://filings.listingrail.com/privacy).
- **Support.** Contact support@listingrail.com or use the subscriber dashboard linked from [https://filings.listingrail.com/docs](https://filings.listingrail.com/docs).
