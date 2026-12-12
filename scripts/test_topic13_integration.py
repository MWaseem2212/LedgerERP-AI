
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient

from ledgererp_ai.main import app


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    test_id = uuid4().hex[:8]

    invoice_id = None
    transaction_id = None

    print("\n========== TOPIC 13 FINAL INTEGRATION TEST ==========\n")

    with TestClient(app) as client:

        try:
            # 1. Application endpoints
            response = client.get("/")
            check(response.status_code == 200, "Root endpoint failed")
            print("[PASS] Root endpoint")

            response = client.get("/health")
            check(response.status_code == 200, "Health endpoint failed")
            check(response.json()["status"] == "healthy", "Health status incorrect")
            print("[PASS] Health endpoint")

            response = client.get("/ready")
            check(response.status_code == 200, "Ready endpoint failed")
            check(response.json()["status"] == "ready", "Ready status incorrect")
            print("[PASS] Readiness endpoint")

            # 2. Database connectivity
            response = client.get("/db-check")
            check(response.status_code == 200, "Database connection failed")
            check(response.json()["status"] == "connected", "DB status incorrect")
            print("[PASS] PostgreSQL connection")

            # 3. Invoice API - Create
            invoice_payload = {
                "supplier_name": f"Topic13 Supplier {test_id}",
                "invoice_number": f"T13-{test_id}",
                "invoice_date": date.today().isoformat(),
                "due_date": (date.today() + timedelta(days=15)).isoformat(),
                "currency": "PKR",
                "subtotal": "5000.00",
                "tax_amount": "850.00",
                "total_amount": "5850.00",
                "source_file": f"topic13-{test_id}.pdf",
                "file_hash": None,
                "extraction_status": "pending",
            }

            response = client.post("/api/v1/invoices/", json=invoice_payload)
            check(response.status_code == 201, f"Invoice creation failed: {response.text}")

            invoice_id = response.json()["id"]
            check(invoice_id is not None, "Invoice ID missing")
            print("[PASS] Invoice creation")

            # 4. Invoice API - Read
            response = client.get(f"/api/v1/invoices/{invoice_id}")
            check(response.status_code == 200, "Invoice read failed")
            check(response.json()["invoice_number"] == invoice_payload["invoice_number"],
                  "Invoice data mismatch")
            print("[PASS] Invoice retrieval")

            # 5. Invoice API - List
            response = client.get("/api/v1/invoices/?skip=0&limit=10")
            check(response.status_code == 200, "Invoice listing failed")
            check(
                any(item["id"] == invoice_id for item in response.json()),
                "Created invoice missing from list",
            )
            print("[PASS] Invoice listing")

            # 6. Invoice API - Update
            response = client.patch(
                f"/api/v1/invoices/{invoice_id}",
                json={"extraction_status": "processed"},
            )
            check(response.status_code == 200, "Invoice update failed")
            check(response.json()["extraction_status"] == "processed",
                  "Invoice update value incorrect")
            print("[PASS] Invoice update")

            # 7. Bank Transaction API - Create
            transaction_payload = {
                "transaction_date": date.today().isoformat(),
                "description": f"Topic13 Bank Test {test_id}",
                "reference": f"T13-REF-{test_id}",
                "amount": "-5850.00",
                "currency": "PKR",
                "external_transaction_id": f"T13-{test_id}",
                "source_file": f"topic13-{test_id}.csv",
                "import_status": "imported",
            }

            response = client.post(
                "/api/v1/bank-transactions/",
                json=transaction_payload,
            )
            check(response.status_code == 201,
                  f"Bank transaction creation failed: {response.text}")

            transaction_id = response.json()["id"]
            check(transaction_id is not None, "Transaction ID missing")
            print("[PASS] Bank transaction creation")

            # 8. Bank Transaction API - Read
            response = client.get(
                f"/api/v1/bank-transactions/{transaction_id}"
            )
            check(response.status_code == 200, "Transaction read failed")
            check(
                response.json()["external_transaction_id"]
                == transaction_payload["external_transaction_id"],
                "Transaction data mismatch",
            )
            print("[PASS] Bank transaction retrieval")

            # 9. Bank Transaction API - List
            response = client.get(
                "/api/v1/bank-transactions/?skip=0&limit=10"
            )
            check(response.status_code == 200, "Transaction listing failed")
            check(
                any(item["id"] == transaction_id for item in response.json()),
                "Created transaction missing from list",
            )
            print("[PASS] Bank transaction listing")

            # 10. Bank Transaction API - Update
            response = client.patch(
                f"/api/v1/bank-transactions/{transaction_id}",
                json={"import_status": "reviewed"},
            )
            check(response.status_code == 200, "Transaction update failed")
            check(response.json()["import_status"] == "reviewed",
                  "Transaction update value incorrect")
            print("[PASS] Bank transaction update")

            # 11. Invalid resource checks
            response = client.get("/api/v1/invoices/-999999")
            check(response.status_code == 404, "Invalid invoice should return 404")

            response = client.get("/api/v1/bank-transactions/-999999")
            check(response.status_code == 404,
                  "Invalid transaction should return 404")
            print("[PASS] Invalid resource handling (404)")

            # 12. Delete APIs
            response = client.delete(
                f"/api/v1/bank-transactions/{transaction_id}"
            )
            check(response.status_code == 204, "Transaction deletion failed")
            transaction_id = None
            print("[PASS] Bank transaction deletion")

            response = client.delete(f"/api/v1/invoices/{invoice_id}")
            check(response.status_code == 204, "Invoice deletion failed")
            invoice_id = None
            print("[PASS] Invoice deletion")

            print("\n========== ALL TESTS PASSED ==========")
            print("SUCCESS: Topic 13 Final Integration Test passed.")

        finally:
            # Cleanup test records if a test fails midway
            if transaction_id is not None:
                client.delete(
                    f"/api/v1/bank-transactions/{transaction_id}"
                )

            if invoice_id is not None:
                client.delete(f"/api/v1/invoices/{invoice_id}")


if __name__ == "__main__":
    main()
