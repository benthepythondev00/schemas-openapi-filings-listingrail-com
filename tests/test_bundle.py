"""Offline unit tests for the FilingWire schema, OpenAPI, Postman, CLI and metadata bundle."""
from __future__ import annotations

import csv
import json
import pathlib
import re
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import build_postman, validate  # noqa: E402
import filingwire_client  # noqa: E402
from filingwire_client import FilingWireError, list_filings, sample_rows  # noqa: E402

EXAMPLES = ROOT / "examples"
SAMPLE_ROWS = json.loads((EXAMPLES / "sample-rows.json").read_text(encoding="utf-8"))


class FixtureHandler(BaseHTTPRequestHandler):
    requests: list[dict] = []

    def log_message(self, format, *args):  # noqa: A002
        pass

    def _send(self, code: int, content_type: str, body: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, payload) -> None:
        self._send(code, "application/json", json.dumps(payload).encode("utf-8"))

    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)
        query = {key: values[0] for key, values in parse_qs(parsed.query).items()}
        type(self).requests.append({"path": parsed.path, "query": query, "auth": self.headers.get("Authorization", "")})
        if parsed.path == "/health":
            return self._json(200, json.loads((EXAMPLES / "health.json").read_text(encoding="utf-8")))
        if parsed.path == "/api/sample.csv":
            body = (EXAMPLES / "sample-filings.csv").read_bytes()
            return self._send(200, "text/csv; charset=utf-8", body)
        if parsed.path == "/api/v1/filings":
            if query.get("limit") == "bad":
                return self._json(400, {"error": "limit must be an integer."})
            if self.headers.get("Authorization") == "Bearer starter_test_key":
                return self._json(403, {"error": "REST API access requires the Agency plan."})
            if self.headers.get("Authorization") != "Bearer agency_test_key":
                return self._json(401, {"error": "Missing or invalid API key."})
            rows = SAMPLE_ROWS[: int(query.get("limit", "2"))]
            return self._json(200, {"count": len(rows), "filings": rows})
        return self._json(404, {"error": "not found"})


class BundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FixtureHandler)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self):
        FixtureHandler.requests.clear()

    def test_validate_local_artifacts(self):
        self.assertEqual(validate.check_schemas_and_examples(), [])
        errors, operations = validate.check_openapi_and_postman()
        self.assertEqual(errors, [])
        self.assertEqual(operations, 3)
        self.assertEqual(validate.check_metadata(), [])

    def test_schema_fields_and_examples(self):
        schema = validate.load_schema("filing.schema.json")
        self.assertEqual(schema["x-csv-header"], validate.CSV_COLUMNS)
        self.assertEqual(len(schema["x-csv-header"]), 18)
        self.assertEqual(set(schema["properties"]), set(validate.API_FIELDS))
        self.assertEqual(len(validate.API_FIELDS), 19)
        self.assertFalse(schema["additionalProperties"])
        rows, errors = validate.load_csv_rows(EXAMPLES / "sample-filings.csv", schema)
        self.assertEqual(errors, [])
        self.assertEqual(len(rows), 25)
        self.assertEqual({row["filing_kind"] for row in rows}, {"sales_tax_permit", "sos_entity", "business_license"})
        self.assertEqual(len(SAMPLE_ROWS), 12)
        self.assertEqual({row["filing_kind"] for row in SAMPLE_ROWS}, {"sales_tax_permit", "sos_entity", "business_license"})
        self.assertTrue(all(row.get("source_id") for row in SAMPLE_ROWS))
        with (EXAMPLES / "sample-filings.csv").open(newline="", encoding="utf-8") as handle:
            raw_rows = [row for row in csv.reader(handle) if not (row and row[0].startswith("#"))]
        self.assertEqual(raw_rows[0], validate.CSV_COLUMNS)
        self.assertEqual(len(raw_rows), 26)

    def test_health_response_and_webhook_examples(self):
        health = json.loads((EXAMPLES / "health.json").read_text(encoding="utf-8"))
        self.assertEqual(health["service"], "FilingWire")
        self.assertTrue(health["ok"])
        self.assertEqual(health["states_configured"], 18)
        self.assertIsInstance(health["total_filings"], int)
        envelope = json.loads((EXAMPLES / "webhook-envelope.json").read_text(encoding="utf-8"))
        self.assertEqual(envelope["event"], "filings.daily_batch")
        self.assertEqual(envelope["count"], len(envelope["filings"]))
        self.assertIn("TCPA", envelope["disclaimer"])
        response = json.loads((EXAMPLES / "filings-response.json").read_text(encoding="utf-8"))
        self.assertEqual(response["count"], len(response["filings"]))
        self.assertEqual(set(response["filings"][0]), set(validate.API_FIELDS))

    def test_validate_rejects_bad_rows_and_accepts_nulls(self):
        schema = validate.load_schema("filing.schema.json")
        row = dict(SAMPLE_ROWS[4])
        self.assertIsNotNone(row["source_id"])
        self.assertEqual(validate.validate(row, schema, schema), [])
        bad = dict(row)
        bad["state"] = "tx"
        bad["filing_kind"] = "permit"
        bad["naics_code"] = "12"
        bad["source_dataset"] = "not-a-url"
        bad["email"] = "person@example.com"
        del bad["entity_name"]
        errors = validate.validate(bad, schema, schema)
        self.assertGreaterEqual(len(errors), 5)
        csv_row = validate.csv_to_row(validate.CSV_COLUMNS, ["TX", "sos_entity", "1", "ACME LLC", "", "LLC", "Active", "", "", "", "", "", "Austin", "", "", "", "Agency", "https://data.texas.gov/x"], schema)
        self.assertEqual(csv_row["dba_name"], None)
        self.assertEqual(validate.validate(csv_row, schema, schema), [])

    def test_client_health_and_sample(self):
        health = filingwire_client.health(self.base)
        self.assertTrue(health["ok"])
        payload = sample_rows(self.base, state="TX", filing_kind="sales_tax_permit", limit=5)
        self.assertEqual(payload["count"], 5)
        self.assertEqual(len(payload["filings"]), 5)
        self.assertTrue(all(row["filing_kind"] == "sales_tax_permit" for row in payload["filings"]))
        self.assertIsNone(payload["filings"][0]["registered_agent"])
        csv_text = filingwire_client.sample_csv(self.base, state="TX")
        self.assertTrue(csv_text.startswith("# FilingWire Public-Record B2B Business Filings Export"))
        self.assertEqual(len(filingwire_client.parse_sample_csv(csv_text)), 25)

    def test_client_filings_auth_and_errors(self):
        payload = list_filings("agency_test_key", self.base, state="TX", limit=2)
        self.assertEqual(payload["count"], 2)
        self.assertIn("source_id", payload["filings"][0])
        with self.assertRaises(FilingWireError) as context:
            list_filings("bad_key", self.base, limit=1)
        self.assertEqual(context.exception.status, 401)
        self.assertIn("Missing or invalid API key", context.exception.message)
        with self.assertRaises(FilingWireError) as context:
            list_filings("starter_test_key", self.base, limit=1)
        self.assertEqual(context.exception.status, 403)
        with self.assertRaises(ValueError):
            list_filings("agency_test_key", self.base, limit=501)
        with self.assertRaises(ValueError):
            sample_rows(self.base, limit=26)

    def test_cli_exits_and_output(self):
        code = filingwire_client.main(["--base-url", self.base, "health"])
        self.assertEqual(code, 0)
        code = filingwire_client.main(["--base-url", self.base, "sample", "--limit", "0"])
        self.assertEqual(code, 2)
        import os
        old = os.environ.pop("FILINGWIRE_API_KEY", None)
        try:
            code = filingwire_client.main(["--base-url", self.base, "filings"])
            self.assertEqual(code, 2)
        finally:
            if old is not None:
                os.environ["FILINGWIRE_API_KEY"] = old
            else:
                os.environ.pop("FILINGWIRE_API_KEY", None)

    def test_postman_is_current_and_has_no_real_key(self):
        rendered = build_postman.serialize(build_postman.build_collection())
        self.assertEqual(
            (ROOT / "postman" / "FilingWire.postman_collection.json").read_text(encoding="utf-8"),
            rendered,
        )
        self.assertIn("fw_live_your_agency_api_key", rendered)
        self.assertIsNone(re.search(r"fw_live_[A-Za-z0-9]{16,}", rendered))
        collection = json.loads(rendered)
        self.assertEqual(collection["variable"][0]["value"], "https://filings.listingrail.com")
        self.assertEqual(len(collection["item"]), 3)

    def test_docs_plain_hyphens_links_and_metadata(self):
        context7 = json.loads((ROOT / "context7.json").read_text(encoding="utf-8"))
        self.assertLessEqual(len(context7["projectTitle"]), 100)
        self.assertLessEqual(len(context7["description"]), 500)
        self.assertGreaterEqual(len(context7["rules"]), 8)
        self.assertEqual(context7["$schema"], "https://context7.com/schema/context7.json")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://filings.listingrail.com",
            "https://filings.listingrail.com/pricing#checkout",
            "https://filings.listingrail.com/docs",
            "https://filings.listingrail.com/api/sample.csv?state=TX",
            "https://github.com/benthepythondev00/schemas-openapi-filings-listingrail-com",
            "https://www.postman.com/benthepythondev0-49426/workspace/filingwire-us-new-business-filings-api/overview",
            "https://www.skills.sh/benthepythondev00/schemas-openapi-filings-listingrail-com",
        ):
            self.assertIn(needle, readme)
        skill_path = ROOT / "skills" / "filingwire-us-new-business-filings" / "SKILL.md"
        skill = skill_path.read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: filingwire-us-new-business-filings\n"))
        self.assertNotIn("](../", skill)
        apis = json.loads((ROOT / "apis.json").read_text(encoding="utf-8"))
        self.assertEqual(apis["apis"][0]["humanURL"], "https://filings.listingrail.com")
        self.assertEqual(apis["apis"][0]["baseURL"], "https://filings.listingrail.com")
        dataset = json.loads((ROOT / "dataset.jsonld").read_text(encoding="utf-8"))
        self.assertEqual(dataset["@type"], "Dataset")
        self.assertGreaterEqual(len(dataset["distribution"]), 2)
        for path in [ROOT / "README.md", ROOT / "llms.txt", ROOT / "CHANGELOG.md", skill_path, *sorted((ROOT / "docs").glob("*.md"))]:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, path.name)
            self.assertNotIn("\u2013", text, path.name)

    def test_public_bundle_has_no_probe_header_or_ui_files(self):
        probe_marker = "X-" + "IE-" + "Probe"
        session_marker = "X-" + "IE-" + "Session"
        ui_suffixes = {".html", ".htm", ".css", ".scss", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".woff", ".woff2"}
        for path in sorted(ROOT.rglob("*")):
            if ".git" in path.parts or "__pycache__" in path.parts or not path.is_file():
                continue
            self.assertNotIn(path.suffix.lower(), ui_suffixes, path.relative_to(ROOT).as_posix())
            if path.suffix.lower() in {".md", ".txt", ".py", ".json", ".csv", ".yml", ".yaml"}:
                text = path.read_text(encoding="utf-8", errors="ignore")
                self.assertNotIn(probe_marker, text, path.relative_to(ROOT).as_posix())
                self.assertNotIn(session_marker, text, path.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    unittest.main()
