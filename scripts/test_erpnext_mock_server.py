
"""Local mock ERPNext HTTP server integration tests.

No live ERPNext requests. All requests go to localhost.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, unquote, parse_qs

import pytest

from ledgererp_ai.core.config import Settings
from ledgererp_ai.services.erpnext_client import (
    ERPNextAPIError,
    ERPNextClient,
)


SUPPLIERS = [
    {
        "name": "Apex Office Supplies",
        "supplier_name": "Apex Office Supplies",
        "country": "Pakistan",
    },
    {
        "name": "BluePeak Logistics",
        "supplier_name": "BluePeak Logistics",
        "country": "Pakistan",
    },
]

PURCHASE_INVOICES = [
    {
        "name": "ACC-PINV-2026-00001",
        "supplier": "Apex Office Supplies",
        "bill_no": "INV-1001",
        "grand_total": 150000,
        "docstatus": 1,
    }
]


class MockERPNextServer(ThreadingHTTPServer):

    def __init__(self, server_address, handler_class):
        super().__init__(server_address, handler_class)
        self.request_log = []
        self.failures_remaining = 0


class MockERPNextHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        # Keep test output clean.
        pass

    def send_json(self, status_code, payload):

        body = json.dumps(payload).encode("utf-8")

        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()

        self.wfile.write(body)

    def do_GET(self):

        parsed = urlsplit(self.path)
        path = unquote(parsed.path)

        self.server.request_log.append({
            "path": path,
            "authorization": self.headers.get("Authorization"),
            "query": parse_qs(parsed.query),
        })

        # Verify Frappe token authentication.
        if self.headers.get("Authorization") != "token mock-key:mock-secret":
            self.send_json(401, {
                "message": "Invalid API credentials"
            })
            return

        # Simulate temporary server failures.
        if path == "/api/resource/Temporary":

            if self.server.failures_remaining > 0:
                self.server.failures_remaining -= 1

                self.send_json(503, {
                    "message": "Temporary server error"
                })
                return

            self.send_json(200, {
                "data": [{"name": "Recovered"}]
            })
            return

        # Simulate permission error.
        if path == "/api/resource/Forbidden":

            self.send_json(403, {
                "message": "Not permitted"
            })
            return

        # Supplier list.
        if path == "/api/resource/Supplier":

            self.send_json(200, {
                "data": SUPPLIERS
            })
            return

        # Purchase Invoice list.
        if path == "/api/resource/Purchase Invoice":

            self.send_json(200, {
                "data": PURCHASE_INVOICES
            })
            return

        # Individual Purchase Invoice.
        if path == (
            "/api/resource/Purchase Invoice/"
            "ACC-PINV-2026-00001"
        ):

            self.send_json(200, {
                "data": {
                    **PURCHASE_INVOICES[0],
                    "currency": "PKR",
                    "outstanding_amount": 0,
                }
            })
            return

        self.send_json(404, {
            "message": "Resource not found"
        })


@pytest.fixture
def mock_server():

    server = MockERPNextServer(
        ("127.0.0.1", 0),
        MockERPNextHandler,
    )

    thread = threading.Thread(
        target=server.serve_forever,
        daemon=True,
    )

    thread.start()

    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def create_client(server):

    config = Settings(
        _env_file=None,
        database_url="postgresql://test:test@localhost:5432/test",
        groq_api_key="test-key",
        erpnext_url=f"http://127.0.0.1:{server.server_port}",
        erpnext_api_key="mock-key",
        erpnext_api_secret="mock-secret",
        erpnext_timeout=3,
        erpnext_max_attempts=3,
    )

    return ERPNextClient(
        config=config,
        sleep=lambda _: None,
    )


def test_mock_server_supplier_retrieval(mock_server):

    client = create_client(mock_server)

    suppliers = client.get_suppliers()

    assert len(suppliers) == 2
    assert suppliers[0]["supplier_name"] == "Apex Office Supplies"

    assert mock_server.request_log[0]["path"] == (
        "/api/resource/Supplier"
    )


def test_mock_server_purchase_invoice_retrieval(mock_server):

    client = create_client(mock_server)

    invoices = client.get_purchase_invoices()

    assert len(invoices) == 1
    assert invoices[0]["bill_no"] == "INV-1001"

    assert mock_server.request_log[0]["authorization"] == (
        "token mock-key:mock-secret"
    )


def test_mock_server_single_invoice_retrieval(mock_server):

    client = create_client(mock_server)

    invoice = client.get_purchase_invoice(
        "ACC-PINV-2026-00001"
    )

    assert invoice["currency"] == "PKR"
    assert invoice["grand_total"] == 150000


def test_mock_server_authentication_failure(mock_server):

    config = Settings(
        _env_file=None,
        database_url="postgresql://test:test@localhost:5432/test",
        groq_api_key="test-key",
        erpnext_url=f"http://127.0.0.1:{mock_server.server_port}",
        erpnext_api_key="wrong-key",
        erpnext_api_secret="wrong-secret",
        erpnext_timeout=3,
        erpnext_max_attempts=3,
    )

    client = ERPNextClient(
        config=config,
        sleep=lambda _: None,
    )

    with pytest.raises(ERPNextAPIError) as exc_info:
        client.get_suppliers()

    assert exc_info.value.status_code == 401

    # Authentication failure must not be retried.
    assert len(mock_server.request_log) == 1


def test_mock_server_temporary_failure_retry(mock_server):

    mock_server.failures_remaining = 2

    client = create_client(mock_server)

    result = client.get_list(
        "Temporary",
        fields=["name"],
    )

    assert result == [{"name": "Recovered"}]

    # Two failures followed by one successful request.
    assert len(mock_server.request_log) == 3


def test_mock_server_permission_error(mock_server):

    client = create_client(mock_server)

    with pytest.raises(ERPNextAPIError) as exc_info:

        client.get_list(
            "Forbidden",
            fields=["name"],
        )

    assert exc_info.value.status_code == 403

    # 403 must not trigger retries.
    assert len(mock_server.request_log) == 1
