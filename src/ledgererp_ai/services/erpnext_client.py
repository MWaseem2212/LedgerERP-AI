"""Reusable read-only ERPNext REST API client."""

from __future__ import annotations

import json
import time
from typing import Any, Callable
from urllib.parse import quote

import requests

from ledgererp_ai.core.config import Settings, settings


class ERPNextConfigurationError(ValueError):
    """ERPNext credentials or configuration are missing or invalid."""


class ERPNextAPIError(RuntimeError):
    """ERPNext API request failed."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class ERPNextClient:

    def __init__(
        self,
        config: Settings = settings,
        session: requests.Session | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ):

        if not all([
            config.erpnext_url,
            config.erpnext_api_key,
            config.erpnext_api_secret,
        ]):
            raise ERPNextConfigurationError(
                "Set ERPNEXT_URL, ERPNEXT_API_KEY and "
                "ERPNEXT_API_SECRET in your environment."
            )

        if config.erpnext_timeout <= 0:
            raise ERPNextConfigurationError(
                "ERPNext timeout must be greater than zero."
            )

        if config.erpnext_max_attempts < 1:
            raise ERPNextConfigurationError(
                "ERPNext max attempts must be at least 1."
            )

        self.base_url = config.erpnext_url.rstrip("/")
        self.timeout = config.erpnext_timeout
        self.max_attempts = config.erpnext_max_attempts

        self._sleep = sleep

        self.session = session or requests.Session()

        self.session.headers.update({
            "Authorization": (
                f"token {config.erpnext_api_key}:"
                f"{config.erpnext_api_secret}"
            ),
            "Accept": "application/json",
        })

    def _get_json(
        self,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:

        url = f"{self.base_url}{path}"
        last_error = None

        for attempt in range(1, self.max_attempts + 1):

            try:

                response = self.session.get(
                    url,
                    params=params,
                    timeout=self.timeout,
                )

                # Retry only temporary server errors.
                if response.status_code >= 500:

                    last_error = ERPNextAPIError(
                        f"ERPNext server error: HTTP {response.status_code}",
                        status_code=response.status_code,
                    )

                    if attempt < self.max_attempts:
                        self._sleep(2 ** (attempt - 1))
                        continue

                    raise last_error

                if response.status_code >= 400:

                    raise ERPNextAPIError(
                        f"ERPNext request failed: HTTP {response.status_code}",
                        status_code=response.status_code,
                    )

                try:
                    payload = response.json()
                except ValueError as exc:
                    raise ERPNextAPIError(
                        "ERPNext returned invalid JSON."
                    ) from exc

                if not isinstance(payload, dict):
                    raise ERPNextAPIError(
                        "Unexpected ERPNext response format."
                    )

                return payload

            except requests.RequestException as exc:

                last_error = exc

                if attempt < self.max_attempts:
                    self._sleep(2 ** (attempt - 1))
                    continue

                break

        raise ERPNextAPIError(
            f"ERPNext GET failed after {self.max_attempts} attempts: "
            f"{last_error}"
        ) from last_error

    def get_list(
        self,
        doctype: str,
        *,
        fields: list[str],
        filters: list[list[Any]] | None = None,
        limit_page_length: int = 100,
        limit_start: int = 0,
        order_by: str | None = None,
    ) -> list[dict[str, Any]]:

        if not doctype.strip():
            raise ValueError("doctype cannot be empty")

        if limit_page_length < 1 or limit_start < 0:
            raise ValueError("Invalid pagination values.")

        params = {
            "fields": json.dumps(fields),
            "limit_page_length": limit_page_length,
            "limit_start": limit_start,
        }

        if filters is not None:
            params["filters"] = json.dumps(filters)

        if order_by:
            params["order_by"] = order_by

        path = f"/api/resource/{quote(doctype, safe='')}"

        payload = self._get_json(path, params=params)

        data = payload.get("data")

        if not isinstance(data, list):
            raise ERPNextAPIError(
                f"Invalid list response for {doctype}."
            )

        return data

    def get_document(
        self,
        doctype: str,
        name: str,
    ) -> dict[str, Any]:

        if not doctype.strip() or not name.strip():
            raise ValueError("doctype and name cannot be empty.")

        path = (
            f"/api/resource/{quote(doctype, safe='')}/"
            f"{quote(name, safe='')}"
        )

        payload = self._get_json(path)

        data = payload.get("data")

        if not isinstance(data, dict):
            raise ERPNextAPIError(
                f"Invalid document response for {doctype}/{name}."
            )

        return data

    def get_suppliers(
        self,
        *,
        limit_page_length: int = 100,
        limit_start: int = 0,
    ) -> list[dict[str, Any]]:

        return self.get_list(
            "Supplier",
            fields=[
                "name",
                "supplier_name",
                "supplier_group",
                "country",
                "disabled",
            ],
            limit_page_length=limit_page_length,
            limit_start=limit_start,
            order_by="modified desc",
        )

    def get_purchase_invoices(
        self,
        *,
        limit_page_length: int = 100,
        limit_start: int = 0,
    ) -> list[dict[str, Any]]:

        return self.get_list(
            "Purchase Invoice",
            fields=[
                "name",
                "supplier",
                "bill_no",
                "bill_date",
                "posting_date",
                "due_date",
                "currency",
                "grand_total",
                "outstanding_amount",
                "docstatus",
            ],
            limit_page_length=limit_page_length,
            limit_start=limit_start,
            order_by="posting_date desc",
        )

    def get_purchase_invoice(
        self,
        invoice_name: str,
    ) -> dict[str, Any]:

        return self.get_document(
            "Purchase Invoice",
            invoice_name,
        )
