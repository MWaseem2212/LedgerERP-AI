
from sqlalchemy import select

from ledgererp_ai.db.session import SessionLocal
from ledgererp_ai.models.invoice import InvoiceDocument
from ledgererp_ai.services.invoice_persistence_service import (
    invoice_persistence_service,
)


FILE_HASH = (
    "530775adccf97c77eceb7a3884eb12c8571c9d9d"
    "3166180f2d3284835ce7d526"
)


def main():
    db = SessionLocal()

    try:
        # Check whether this invoice already exists.
        existing = db.scalar(
            select(InvoiceDocument).where(
                InvoiceDocument.file_hash == FILE_HASH
            )
        )

        if existing:
            print(
                "Invoice already exists:",
                existing.id,
                existing.supplier_name,
                existing.invoice_number,
            )
            return

        result = invoice_persistence_service.persist(
            db,
            FILE_HASH,
        )

        print("\nPersistence result:")
        print(result)

        saved = db.get(
            InvoiceDocument,
            result["invoice_id"],
        )

        assert saved is not None
        assert saved.file_hash == FILE_HASH
        assert saved.supplier_name == result["supplier_name"]
        assert saved.invoice_number == result["invoice_number"]

        print("\nDatabase verification: PASSED")
        print("Invoice ID:", saved.id)
        print("Supplier:", saved.supplier_name)
        print("Invoice:", saved.invoice_number)
        print("Status:", saved.extraction_status)

        print("\n========== TOPIC 8 TEST PASSED ==========")

    finally:
        db.close()


if __name__ == "__main__":
    main()
