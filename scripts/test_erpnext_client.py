import json

import pytest
import requests

from ledgererp_ai.core.config import Settings
from ledgererp_ai.services.erpnext_client import (
    ERPNextAPIError,
    ERPNextClient,
    ERPNextConfigurationError,
)


def make_settings(**overrides):

    values = {
        "database_url": "postgresql://test:test@localhost:5432/test",
        "groq_api_key": "test-key",
        "erpnext_url": "https://example.erpnext.com",
        "erpnext_api_key": "test-key",
        "erpnext_api_secret": "test-secret",
        "erpnext_timeout": 7.0,
        "erpnext_max_attempts": 3,
    }

    values.update(overrides)

    return Settings(_env_file=None, **values)


class FakeResponse:

    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def json(self):
        return self.payload


class FakeSession:

    def __init__(self, outcomes):

        self.headers = {}
        self.outcomes = list(outcomes)
        self.calls = []

    def get(self, url, params=None, timeout=None):

        self.calls.append({
            "url": url,
            "params": params,
            "timeout": timeout,
        })

        outcome = self.outcomes.pop(0)

        if isinstance(outcome, Exception):
            raise outcome

        return outcome


def test_authentication_and_timeout():

    session = FakeSession([
        FakeResponse({"data": []})
    ])

    client = ERPNextClient(
        make_settings(),
        session=session,
        sleep=lambda _: None,
    )

    assert (
        session.headers["Authorization"]
        == "token test-key:test-secret"
    )

    client.get_suppliers()

    assert session.calls[0]["timeout"] == 7.0


def test_supplier_retrieval():

    session = FakeSession([
        FakeResponse({
            "data": [
                {"name": "Apex Office Supplies"}
            ]
        })
    ])

    client = ERPNextClient(
        make_settings(),
        session=session,
        sleep=lambda _: None,
    )

    result = client.get_suppliers()

    assert len(result) == 1
    assert result[0]["name"] == "Apex Office Supplies"


def test_supplier_pagination():

    session = FakeSession([
        FakeResponse({"data": []})
    ])

    client = ERPNextClient(
        make_settings(),
        session=session,
        sleep=lambda _: None,
    )

    client.get_suppliers(
        limit_page_length=25,
        limit_start=25,
    )

    params = session.calls[0]["params"]

    assert params["limit_page_length"] == 25
    assert params["limit_start"] == 25

    assert "supplier_name" in json.loads(
        params["fields"]
    )


def test_purchase_invoice_retrieval():

    session = FakeSession([
        FakeResponse({
            "data": [
                {
                    "name": "PINV-0001",
                    "supplier": "Apex Office Supplies",
                }
            ]
        })
    ])

    client = ERPNextClient(
        make_settings(),
        session=session,
        sleep=lambda _: None,
    )

    result = client.get_purchase_invoices()

    assert result[0]["name"] == "PINV-0001"


def test_single_purchase_invoice():

    session = FakeSession([
        FakeResponse({
            "data": {
                "name": "PINV-0001",
                "bill_no": "INV-1001",
            }
        })
    ])

    client = ERPNextClient(
        make_settings(),
        session=session,
        sleep=lambda _: None,
    )

    result = client.get_purchase_invoice("PINV-0001")

    assert result["bill_no"] == "INV-1001"


def test_retry_after_timeout():

    session = FakeSession([
        requests.Timeout("temporary timeout"),
        FakeResponse({"data": []}),
    ])

    sleeps = []

    client = ERPNextClient(
        make_settings(),
        session=session,
        sleep=sleeps.append,
    )

    client.get_suppliers()

    assert len(session.calls) == 2
    assert sleeps == [1]


def test_client_error_not_retried():

    session = FakeSession([
        FakeResponse(
            {"message": "Not permitted"},
            status_code=403,
        )
    ])

    client = ERPNextClient(
        make_settings(),
        session=session,
        sleep=lambda _: None,
    )

    with pytest.raises(ERPNextAPIError):
        client.get_suppliers()

    assert len(session.calls) == 1


def test_missing_credentials():

    config = make_settings(
        erpnext_api_secret=None
    )

    with pytest.raises(ERPNextConfigurationError):

        ERPNextClient(
            config,
            session=FakeSession([]),
            sleep=lambda _: None,
        )


def test_server_error_bounded_retries():

    session = FakeSession([
        FakeResponse({}, status_code=503),
        FakeResponse({}, status_code=503),
        FakeResponse({}, status_code=503),
    ])

    sleeps = []

    client = ERPNextClient(
        make_settings(),
        session=session,
        sleep=sleeps.append,
    )

    with pytest.raises(ERPNextAPIError):
        client.get_suppliers()

    assert len(session.calls) == 3
    assert sleeps == [1, 2]
