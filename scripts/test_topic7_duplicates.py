
from ledgererp_ai.db.session import SessionLocal
from ledgererp_ai.models.invoice import InvoiceDocument
from ledgererp_ai.services.invoice_duplicate_service import (
    invoice_duplicate_service,
)


FILE_HASH = (
    "530775adccf97c77eceb7a3884eb12c8571c9d9d"
    "3166180f2d3284835ce7d526"
)


def main():
    db = SessionLocal()

    try:
        # Temporary existing invoice for duplicate testing.
        existing_invoice = InvoiceDocument(
            supplier_name="Apex Office Supplies",
            invoice_number="INV-1001",
            source_file="temporary-topic7-test.pdf",
            extraction_status="extracted",
        )

        db.add(existing_invoice)
        db.flush()

        result = invoice_duplicate_service.detect(
            db,
            FILE_HASH,
        )

        print("Duplicate detection result:")
        print(result)

        assert result["duplicate"] is True
        assert result["duplicate_type"] == "DUPLICATE_INVOICE"
        assert result["status"] == "duplicate"

        print("\n========== TOPIC 7 TEST PASSED ==========")

    finally:
        # Remove temporary record; no permanent test data.
        db.rollback()
        db.close()


if __name__ == "__main__":
    main()
