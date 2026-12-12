
"""Application-level operations for invoice documents."""

from typing import Any

from sqlalchemy.orm import Session

from ledgererp_ai.models.invoice import InvoiceDocument
from ledgererp_ai.repositories.invoice_repository import InvoiceRepository


class InvoiceService:
    """Coordinates invoice use-cases and delegates persistence to repository."""

    def __init__(
        self,
        repository: InvoiceRepository | None = None,
    ) -> None:
        self.repository = repository or InvoiceRepository()

    def create_invoice(
        self,
        db: Session,
        data: dict[str, Any],
    ) -> InvoiceDocument:
        return self.repository.create(db, data)

    def get_invoice(
        self,
        db: Session,
        invoice_id: int,
    ) -> InvoiceDocument | None:
        return self.repository.get_by_id(db, invoice_id)

    def list_invoices(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[InvoiceDocument]:
        return self.repository.list(db, skip=skip, limit=limit)

    def update_invoice(
        self,
        db: Session,
        invoice_id: int,
        data: dict[str, Any],
    ) -> InvoiceDocument | None:
        invoice = self.repository.get_by_id(db, invoice_id)

        if invoice is None:
            return None

        return self.repository.update(db, invoice, data)

    def delete_invoice(
        self,
        db: Session,
        invoice_id: int,
    ) -> bool:
        invoice = self.repository.get_by_id(db, invoice_id)

        if invoice is None:
            return False

        self.repository.delete(db, invoice)
        return True

    def find_duplicate_by_hash(
        self,
        db: Session,
        file_hash: str,
    ) -> InvoiceDocument | None:
        return self.repository.get_by_file_hash(db, file_hash)

    def find_duplicate_by_supplier_invoice(
        self,
        db: Session,
        supplier_name: str,
        invoice_number: str,
    ) -> InvoiceDocument | None:
        return self.repository.get_by_supplier_invoice(
            db,
            supplier_name,
            invoice_number,
        )


