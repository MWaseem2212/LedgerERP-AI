"""Smoke test for Topic 11 Repository + Service architecture."""

from datetime import date
from decimal import Decimal
from uuid import uuid4

from ledgererp_ai.db.session import SessionLocal
from ledgererp_ai.repositories.invoice_repository import InvoiceRepository
from ledgererp_ai.repositories.bank_transaction_repository import BankTransactionRepository
from ledgererp_ai.services.invoice_service import InvoiceService
from ledgererp_ai.services.bank_transaction_service import BankTransactionService


def main() -> None:
    tag = uuid4().hex[:8]
    invoice_service = InvoiceService(InvoiceRepository())
    transaction_service = BankTransactionService(BankTransactionRepository())
    invoice_id = None
    transaction_id = None

    with SessionLocal() as db:
        try:
            invoice = invoice_service.create_invoice(db, {
                "supplier_name": f"Topic11 Test Supplier {tag}",
                "invoice_number": f"T11-{tag}",
                "invoice_date": date.today(),
                "due_date": date.today(),
                "currency": "PKR",
                "subtotal": Decimal("2000.00"),
                "tax_amount": Decimal("340.00"),
                "total_amount": Decimal("2340.00"),
                "source_file": f"topic11-test-{tag}.pdf",
                "extraction_status": "pending",
            })
            invoice_id = invoice.id
            assert invoice_service.get_invoice(db, invoice_id) is not None
            assert any(x.id == invoice_id for x in invoice_service.list_invoices(db))
            invoice = invoice_service.update_invoice(db, invoice_id, {"extraction_status": "processed"})
            assert invoice is not None and invoice.extraction_status == "processed"

            transaction = transaction_service.create_transaction(db, {
                "transaction_date": date.today(),
                "description": f"Topic11 architecture test {tag}",
                "reference": f"T11-REF-{tag}",
                "amount": Decimal("-2340.00"),
                "currency": "PKR",
                "external_transaction_id": f"T11-{tag}",
                "source_file": f"topic11-test-{tag}.csv",
                "import_status": "imported",
            })
            transaction_id = transaction.id
            assert transaction_service.get_transaction(db, transaction_id) is not None
            assert any(x.id == transaction_id for x in transaction_service.list_transactions(db))
            transaction = transaction_service.update_transaction(db, transaction_id, {"import_status": "reviewed"})
            assert transaction is not None and transaction.import_status == "reviewed"

            assert transaction_service.delete_transaction(db, transaction_id) is True
            transaction_id = None
            assert invoice_service.delete_invoice(db, invoice_id) is True
            invoice_id = None

            assert invoice_service.get_invoice(db, -999999) is None
            assert invoice_service.delete_invoice(db, -999999) is False
            print("SUCCESS: Topic 11 Repository + Service test passed.")
        finally:
            if transaction_id is not None:
                transaction_service.delete_transaction(db, transaction_id)
            if invoice_id is not None:
                invoice_service.delete_invoice(db, invoice_id)


if __name__ == "__main__":
    main()
