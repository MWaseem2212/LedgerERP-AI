"""Smoke test for Topic 10 CRUD functions. Creates test rows and removes them."""

from datetime import date
from decimal import Decimal
from uuid import uuid4

from ledgererp_ai.crud import (
    create_bank_transaction,
    create_invoice_document,
    delete_bank_transaction,
    delete_invoice_document,
    get_bank_transaction,
    get_invoice_document,
    list_bank_transactions,
    list_invoice_documents,
    update_bank_transaction,
    update_invoice_document,
)
from ledgererp_ai.db.session import SessionLocal


def main() -> None:
    tag = uuid4().hex[:8]
    invoice_id = None
    transaction_id = None

    with SessionLocal() as db:
        try:
            invoice = create_invoice_document(
                db,
                {
                    "supplier_name": f"Topic10 Test Supplier {tag}",
                    "invoice_number": f"T10-{tag}",
                    "invoice_date": date.today(),
                    "due_date": date.today(),
                    "currency": "PKR",
                    "subtotal": Decimal("1000.00"),
                    "tax_amount": Decimal("170.00"),
                    "total_amount": Decimal("1170.00"),
                    "source_file": f"topic10-test-{tag}.pdf",
                    "extraction_status": "pending",
                },
            )
            invoice_id = invoice.id
            assert get_invoice_document(db, invoice_id) is not None
            assert any(row.id == invoice_id for row in list_invoice_documents(db, skip=0, limit=100))
            update_invoice_document(db, invoice, {"extraction_status": "processed"})
            assert get_invoice_document(db, invoice_id).extraction_status == "processed"

            transaction = create_bank_transaction(
                db,
                {
                    "transaction_date": date.today(),
                    "description": f"Topic10 CRUD test {tag}",
                    "reference": f"REF-{tag}",
                    "amount": Decimal("-1170.00"),
                    "currency": "PKR",
                    "external_transaction_id": f"T10-{tag}",
                    "source_file": f"topic10-bank-test-{tag}.csv",
                    "import_status": "imported",
                },
            )
            transaction_id = transaction.id
            assert get_bank_transaction(db, transaction_id) is not None
            assert any(row.id == transaction_id for row in list_bank_transactions(db, skip=0, limit=100))
            update_bank_transaction(db, transaction, {"import_status": "reviewed"})
            assert get_bank_transaction(db, transaction_id).import_status == "reviewed"

            delete_bank_transaction(db, transaction)
            transaction_id = None
            delete_invoice_document(db, invoice)
            invoice_id = None

            print("SUCCESS: Topic 10 CRUD smoke test passed (Create, Read, Update, Delete).")
        finally:
            # Clean up test rows if an assertion or operation fails midway.
            if transaction_id is not None:
                leftover = get_bank_transaction(db, transaction_id)
                if leftover is not None:
                    delete_bank_transaction(db, leftover)
            if invoice_id is not None:
                leftover = get_invoice_document(db, invoice_id)
                if leftover is not None:
                    delete_invoice_document(db, leftover)


if __name__ == "__main__":
    main()
