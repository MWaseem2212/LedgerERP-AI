"""Backward-compatible CRUD functions; new code should use InvoiceService."""

from typing import Any
from sqlalchemy.orm import Session
from ledgererp_ai.models.invoice import InvoiceDocument
from ledgererp_ai.services.invoice_service import InvoiceService

_service = InvoiceService()


def create_invoice_document(db: Session, data: dict[str, Any]) -> InvoiceDocument:
    return _service.create_invoice(db, data)


def get_invoice_document(db: Session, invoice_id: int) -> InvoiceDocument | None:
    return _service.get_invoice(db, invoice_id)


def list_invoice_documents(db: Session, *, skip: int = 0, limit: int = 100) -> list[InvoiceDocument]:
    return _service.list_invoices(db, skip=skip, limit=limit)


def update_invoice_document(db: Session, invoice: InvoiceDocument, data: dict[str, Any]) -> InvoiceDocument:
    updated = _service.update_invoice(db, invoice.id, data)
    if updated is None:
        raise LookupError(f"InvoiceDocument {invoice.id} was not found")
    return updated


def delete_invoice_document(db: Session, invoice: InvoiceDocument) -> None:
    _service.delete_invoice(db, invoice.id)
