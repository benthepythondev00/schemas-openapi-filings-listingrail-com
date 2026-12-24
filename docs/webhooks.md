# FilingWire webhooks

FilingWire delivers one JSON webhook POST per daily batch for subscribers on the Pro plan (up to 5 webhook URLs) and the Agency plan (up to 25 webhook URLs). Starter does not include webhooks. Configure the destination URL in the FilingWire dashboard; deliveries go to that HTTPS URL with the signed batch body.

The envelope shape is defined by [`../schemas/webhook-envelope.schema.json`](../schemas/webhook-envelope.schema.json). A real-row example is in [`../examples/webhook-envelope.json`](../examples/webhook-envelope.json).

## Envelope

```json
{
  "event": "filings.daily_batch",
  "batch_date": "2026-12-24",
  "count": 1,
  "disclaimer": "Public-record B2B business filings only. FilingWire does not scrape, guess, or sell personal consumer data, SSNs, residential credit records, or unverified personal emails/phones. Buyers are solely responsible for TCPA, Do-Not-Call (DNC), CAN-SPAM, and state marketing compliance.",
  "filings": [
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
  ]
}
```

`event` is always `filings.daily_batch`. `batch_date` is the UTC batch date in `YYYY-MM-DD` form. `count` equals `len(filings)`. Each item in `filings` has the 19-field REST API row shape: the 18 CSV columns plus `source_id`. `disclaimer` repeats the public-record and TCPA, Do-Not-Call and CAN-SPAM notice.

## Headers

| Header | Value | Purpose |
| --- | --- | --- |
| `X-FilingWire-Timestamp` | Unix seconds as a string | Timestamp included in the signed payload. |
| `X-FilingWire-Signature` | `sha256=<hex>` | HMAC-SHA256 digest of `"<timestamp>." + raw_body`. |
| `X-FilingWire-Idempotency-Key` | Stable per subscriber and batch date | Deduplicate retries so a batch is processed once. |
| `Content-Type` | `application/json` | JSON envelope body. |
| `User-Agent` | `FilingWire-Webhook/1.0` | Identifies the sender. |

## Signature scheme

The signed message is the timestamp string, one period, then the exact raw HTTP request body bytes:

```
message = timestamp.encode("utf-8") + b"." + raw_body
signature = "sha256=" + HMAC-SHA256(secret, message).hexdigest()
```

The body is compact JSON (`separators=(",", ":")`) with non-ASCII escaped. Verify the HMAC over the raw request body as received. Do not parse the JSON and re-serialize it before verification. Compare the signature in constant time.

## Python verifier (standard library)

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

Use it before `json.loads(body)`. In a Flask, FastAPI, Starlette or plain WSGI handler, keep the raw body bytes instead of letting the framework re-encode the JSON.

## Node.js verifier (standard library)

```javascript
import crypto from "node:crypto";

export function verifyFilingWire(rawBody, timestamp, signature, secret) {
  const expected = "sha256=" + crypto
    .createHmac("sha256", secret)
    .update(timestamp + ".")
    .update(rawBody)
    .digest("hex");
  const a = Buffer.from(expected);
  const b = Buffer.from(String(signature).trim());
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}
```

## Replay and duplicate handling

1. Read the raw body once as bytes.
2. Verify the signature against `X-FilingWire-Timestamp` and `X-FilingWire-Signature` with your webhook secret.
3. Reject timestamps outside a short window. The bundled n8n verifier in the related `filingwire-open-schema` repository rejects timestamps older than 5 minutes; apply the same window in your receiver.
4. Parse and validate the body against `schemas/webhook-envelope.schema.json`, then against `schemas/filing.schema.json` for rows as needed.
5. Record `X-FilingWire-Idempotency-Key` in a durable table with a unique constraint before processing rows. If the key already exists, return HTTP 200 without processing the batch again.
6. Return HTTP 2xx quickly. The server logs non-2xx responses as failed deliveries.

## Delivery notes

- Deliveries run with the daily filing sync and cover the subscriber's configured state and filter selection.
- A webhook URL must use `https://`. Plain HTTP URLs are skipped.
- The webhook secret is generated per subscriber and shown in the FilingWire dashboard. Treat it like an API key and never commit it or print it in logs.
- The webhook carries public-record B2B business filings only. Buyers are responsible for TCPA, Do-Not-Call, CAN-SPAM and state marketing compliance.

For webhook setup on another platform, see [https://filings.listingrail.com/docs](https://filings.listingrail.com/docs) and the n8n and Clay examples in [https://github.com/benthepythondev00/filingwire-open-schema](https://github.com/benthepythondev00/filingwire-open-schema).
