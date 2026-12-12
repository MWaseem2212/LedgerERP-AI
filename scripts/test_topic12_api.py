from datetime import date
from uuid import uuid4

from fastapi.testclient import TestClient

from ledgererp_ai.main import app


def main():

    tag = uuid4().hex[:8]

    client = TestClient(app)

    invoice_id = None
    transaction_id = None

    try:

        # -----------------------
        # INVOICE CREATE
        # -----------------------

        invoice_data = {
            "supplier_name": f"Topic12 Supplier {tag}",
            "invoice_number": f"T12-{tag}",
            "invoice_date": date.today().isoformat(),
            "due_date": date.today().isoformat(),
            "currency": "PKR",
            "subtotal": "2000.00",
            "tax_amount": "340.00",
            "total_amount": "2340.00",
            "source_file": f"topic12-{tag}.pdf",
            "extraction_status": "pending"
        }

        response = client.post(
            "/api/v1/invoices",
            json=invoice_data
        )

        assert response.status_code == 201, response.text

        invoice_id = response.json()["id"]

        # GET
        response = client.get(
            f"/api/v1/invoices/{invoice_id}"
        )

        assert response.status_code == 200, response.text

        # LIST
        response = client.get(
            "/api/v1/invoices",
            params={"skip": 0, "limit": 10}
        )

        assert response.status_code == 200, response.text

        # UPDATE
        response = client.patch(
            f"/api/v1/invoices/{invoice_id}",
            json={"extraction_status": "processed"}
        )

        assert response.status_code == 200, response.text

        assert response.json()["extraction_status"] == "processed"

        # -----------------------
        # BANK TRANSACTION
        # -----------------------

        transaction_data = {
            "transaction_date": date.today().isoformat(),
            "description": f"Topic12 Bank Test {tag}",
            "reference": f"T12-REF-{tag}",
            "amount": "-2340.00",
            "currency": "PKR",
            "external_transaction_id": f"T12-{tag}",
            "source_file": f"topic12-{tag}.csv",
            "import_status": "imported"
        }

        response = client.post(
            "/api/v1/bank-transactions",
            json=transaction_data
        )

        assert response.status_code == 201, response.text

        transaction_id = response.json()["id"]

        # GET
        response = client.get(
            f"/api/v1/bank-transactions/{transaction_id}"
        )

        assert response.status_code == 200, response.text

        # LIST
        response = client.get(
            "/api/v1/bank-transactions",
            params={"skip": 0, "limit": 10}
        )

        assert response.status_code == 200, response.text

        # UPDATE
        response = client.patch(
            f"/api/v1/bank-transactions/{transaction_id}",
            json={"import_status": "reviewed"}
        )

        assert response.status_code == 200, response.text

        assert response.json()["import_status"] == "reviewed"

        # DELETE
        response = client.delete(
            f"/api/v1/bank-transactions/{transaction_id}"
        )

        assert response.status_code == 204

        transaction_id = None

        response = client.delete(
            f"/api/v1/invoices/{invoice_id}"
        )

        assert response.status_code == 204

        invoice_id = None

        # NOT FOUND
        assert client.get(
            "/api/v1/invoices/-999999"
        ).status_code == 404

        assert client.get(
            "/api/v1/bank-transactions/-999999"
        ).status_code == 404

        print(
            "SUCCESS: Topic 12 API integration test passed."
        )

    finally:

        if transaction_id is not None:
            client.delete(
                f"/api/v1/bank-transactions/{transaction_id}"
            )

        if invoice_id is not None:
            client.delete(
                f"/api/v1/invoices/{invoice_id}"
            )


if __name__ == "__main__":
    main()