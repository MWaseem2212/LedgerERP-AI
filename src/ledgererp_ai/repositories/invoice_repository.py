
"""Database persistence operations for InvoiceDocument."""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ledgererp_ai.models.invoice import InvoiceDocument


_ALLOWED_FIELDS = {
    "supplier_name",
    "invoice_number",
    "invoice_date",
    "due_date",
    "currency",
    "subtotal",
    "tax_amount",
    "total_amount",
    "source_file",
    "file_hash",
    "extraction_status",
}


def _validate_fields(data: dict[str, Any]) -> None:
    unknown = set(data) - _ALLOWED_FIELDS
    if unknown:
        raise ValueError(
            f"Unsupported InvoiceDocument fields: {sorted(unknown)}"
        )


class InvoiceRepository:
    """Contains SQLAlchemy operations only; no business workflow decisions."""

    def create(self, db: Session, data: dict[str, Any]) -> InvoiceDocument:
        _validate_fields(data)
        invoice = InvoiceDocument(**data)
        db.add(invoice)
        db.commit()
        db.refresh(invoice)
        return invoice

    def get_by_id(
        self,
        db: Session,
        invoice_id: int,
    ) -> InvoiceDocument | None:
        return db.get(InvoiceDocument, invoice_id)

    def get_by_file_hash(
        self,
        db: Session,
        file_hash: str,
    ) -> InvoiceDocument | None:
        statement = select(InvoiceDocument).where(
            InvoiceDocument.file_hash == file_hash
        )
        return db.scalar(statement)

    def get_by_supplier_invoice(
        self,
        db: Session,
        supplier_name: str,
        invoice_number: str,
    ) -> InvoiceDocument | None:
        # Normalize case and remove whitespace differences for comparison.
        normalized_supplier = func.regexp_replace(
            func.lower(func.trim(InvoiceDocument.supplier_name)),
            r"\s+",
            " ",
            "g",
        )

        normalized_invoice_number = func.regexp_replace(
            func.lower(func.trim(InvoiceDocument.invoice_number)),
            r"\s+",
            "",
            "g",
        )

        candidate_supplier = " ".join(supplier_name.casefold().split())
        candidate_invoice_number = "".join(
            invoice_number.casefold().split()
        )

        statement = (
            select(InvoiceDocument)
            .where(
                normalized_supplier == candidate_supplier,
                normalized_invoice_number == candidate_invoice_number,
            )
            .order_by(InvoiceDocument.id)
            .limit(1)
        )

        return db.scalar(statement)

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[InvoiceDocument]:
        if skip < 0:
            raise ValueError("skip must be >= 0")
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")

        statement = (
            select(InvoiceDocument)
            .order_by(InvoiceDocument.id)
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(statement).all())

    def update(
        self,
        db: Session,
        invoice: InvoiceDocument,
        data: dict[str, Any],
    ) -> InvoiceDocument:
        _validate_fields(data)

        for field, value in data.items():
            setattr(invoice, field, value)

        db.add(invoice)
        db.commit()
        db.refresh(invoice)
        return invoice

    def delete(self, db: Session, invoice: InvoiceDocument) -> None:
        db.delete(invoice)
        db.commit()
