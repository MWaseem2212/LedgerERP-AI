"""Persist validated and extracted supplier invoices."""

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ledgererp_ai.services.invoice_ai_extraction_service import (
    invoice_ai_extraction_service,
)
from ledgererp_ai.services.invoice_validation_service import (
    invoice_validation_service,
)
from ledgererp_ai.services.invoice_duplicate_service import (
    invoice_duplicate_service,
)
from ledgererp_ai.services.invoice_service import InvoiceService


class InvoicePersistenceService:
    """Coordinates extraction, validation, duplicate detection and saving."""

    def __init__(
        self,
        invoice_service: InvoiceService | None = None,
    ):
        self.invoice_service = invoice_service or InvoiceService()

    @staticmethod
    def _to_decimal(value, field_name: str) -> Decimal | None:
        if value is None:
            return None

        try:
            result = Decimal(str(value))

            if not result.is_finite():
                raise ValueError

            return result.quantize(Decimal("0.01"))

        except (InvalidOperation, ValueError, TypeError):
            raise HTTPException(
                status_code=422,
                detail=f"Invalid financial value: {field_name}",
            )

    @staticmethod
    def _to_date(value, field_name: str) -> date | None:
        if value is None:
            return None

        try:
            return date.fromisoformat(value)

        except (ValueError, TypeError):
            raise HTTPException(
                status_code=422,
                detail=f"Invalid date: {field_name}",
            )

    def persist(self, db: Session, file_hash: str) -> dict:
        # 1. Validate file hash.
        if not re.fullmatch(r"[a-fA-F0-9]{64}", file_hash):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file hash",
            )

        file_hash = file_hash.lower()

        # 2. Confirm uploaded PDF exists.
        source_path = Path("data/uploads") / f"{file_hash}.pdf"

        if not source_path.is_file():
            raise HTTPException(
                status_code=404,
                detail="Uploaded invoice PDF was not found.",
            )

        # 3. Extract invoice data only once.
        extraction_result = invoice_ai_extraction_service.extract(
            file_hash
        )

        extraction = extraction_result["extraction"]

        # 4. Validate extracted financial data.
        validation = invoice_validation_service.validate(
            file_hash,
            extraction_result=extraction_result,
        )

        if validation["validation_status"] == "invalid":
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Invoice failed financial validation.",
                    "errors": validation["errors"],
                    "warnings": validation["warnings"],
                },
            )

        # 5. Essential identity fields are mandatory for persistence.
        supplier_name = extraction.get("supplier_name")
        invoice_number = extraction.get("invoice_number")

        if not supplier_name or not invoice_number:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Supplier name and invoice number are required "
                    "before invoice persistence."
                ),
            )

        # 6. Check existing database records.
        duplicate = invoice_duplicate_service.detect(
            db,
            file_hash,
            extraction_result=extraction_result,
        )

        if duplicate["duplicate"]:
            raise HTTPException(
                status_code=409,
                detail=duplicate,
            )

        # 7. Convert extracted values to database types.
        invoice_date = self._to_date(
            extraction.get("invoice_date"),
            "invoice_date",
        )

        due_date = self._to_date(
            extraction.get("due_date"),
            "due_date",
        )

        subtotal = self._to_decimal(
            extraction.get("subtotal"),
            "subtotal",
        )

        tax_amount = self._to_decimal(
            extraction.get("tax_amount"),
            "tax_amount",
        )

        total_amount = self._to_decimal(
            extraction.get("grand_total"),
            "grand_total",
        )

        # Currency defaults to PKR for this Pakistan-focused MVP
        # when the document does not explicitly provide a currency.
        currency = (
            extraction.get("currency") or "PKR"
        ).upper()

        if len(currency) != 3:
            raise HTTPException(
                status_code=422,
                detail="Invalid currency code.",
            )

        # 8. Save the invoice.
        extraction_status = (
            "needs_review"
            if validation["validation_status"] == "needs_review"
            else "valid"
        )

        invoice_data = {
            "supplier_name": supplier_name.strip(),
            "invoice_number": invoice_number.strip(),
            "invoice_date": invoice_date,
            "due_date": due_date,
            "currency": currency,
            "subtotal": subtotal,
            "tax_amount": tax_amount,
            "total_amount": total_amount,
            "source_file": str(source_path),
            "file_hash": file_hash,
            "extraction_status": extraction_status,
        }

        try:
            saved_invoice = self.invoice_service.create_invoice(
                db,
                invoice_data,
            )

        except IntegrityError as exc:
            db.rollback()

            raise HTTPException(
                status_code=409,
                detail=(
                    "Invoice could not be saved because a duplicate "
                    "record already exists."
                ),
            ) from exc

        # 9. Return persisted record and validation result.
        return {
            "message": "Invoice successfully saved to PostgreSQL.",
            "invoice_id": saved_invoice.id,
            "supplier_name": saved_invoice.supplier_name,
            "invoice_number": saved_invoice.invoice_number,
            "invoice_date": saved_invoice.invoice_date,
            "due_date": saved_invoice.due_date,
            "currency": saved_invoice.currency,
            "subtotal": saved_invoice.subtotal,
            "tax_amount": saved_invoice.tax_amount,
            "total_amount": saved_invoice.total_amount,
            "file_hash": saved_invoice.file_hash,
            "extraction_status": saved_invoice.extraction_status,
            "validation_status": validation["validation_status"],
            "warnings": validation["warnings"],
        }


invoice_persistence_service = InvoicePersistenceService()
