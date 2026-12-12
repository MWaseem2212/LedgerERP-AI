
"""Detect duplicate invoice documents before database persistence."""

import re

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ledgererp_ai.services.invoice_ai_extraction_service import (
    invoice_ai_extraction_service,
)
from ledgererp_ai.services.invoice_service import InvoiceService


class InvoiceDuplicateService:
    """Detect file-level and invoice-level duplicates."""

    def __init__(
        self,
        invoice_service: InvoiceService | None = None,
    ) -> None:
        self.invoice_service = invoice_service or InvoiceService()

    def detect(
    self,
    db: Session,
    file_hash: str,
    extraction_result: dict | None = None,
) -> dict:
        if not re.fullmatch(r"[a-fA-F0-9]{64}", file_hash):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file hash",
            )

        file_hash = file_hash.lower()

        # First check whether this PDF hash already exists in our database.
        existing_file = self.invoice_service.find_duplicate_by_hash(
            db,
            file_hash,
        )

        if existing_file is not None:
            return {
                "file_hash": file_hash,
                "duplicate": True,
                "duplicate_type": "DUPLICATE_FILE",
                "message": "This exact PDF has already been registered.",
                "existing_invoice_id": existing_file.id,
                "existing_supplier_name": existing_file.supplier_name,
                "existing_invoice_number": existing_file.invoice_number,
                "status": "duplicate",
            }

        # Extract supplier and invoice number for invoice-level lookup.
        result = extraction_result or invoice_ai_extraction_service.extract(file_hash)
        extraction = result["extraction"]

        supplier_name = extraction.get("supplier_name")
        invoice_number = extraction.get("invoice_number")

        if not supplier_name or not invoice_number:
            return {
                "file_hash": file_hash,
                "duplicate": False,
                "duplicate_type": "UNDETERMINED",
                "message": (
                    "Supplier name or invoice number is missing. "
                    "Manual review is required."
                ),
                "existing_invoice_id": None,
                "existing_supplier_name": None,
                "existing_invoice_number": None,
                "status": "needs_review",
            }

        existing_invoice = (
            self.invoice_service.find_duplicate_by_supplier_invoice(
                db,
                supplier_name,
                invoice_number,
            )
        )

        if existing_invoice is not None:
            return {
                "file_hash": file_hash,
                "duplicate": True,
                "duplicate_type": "DUPLICATE_INVOICE",
                "message": (
                    "An invoice with the same normalized supplier name "
                    "and invoice number already exists."
                ),
                "existing_invoice_id": existing_invoice.id,
                "existing_supplier_name": existing_invoice.supplier_name,
                "existing_invoice_number": existing_invoice.invoice_number,
                "status": "duplicate",
            }

        return {
            "file_hash": file_hash,
            "duplicate": False,
            "duplicate_type": "NOT_DUPLICATE",
            "message": (
                "No matching invoice was found in the local database."
            ),
            "existing_invoice_id": None,
            "existing_supplier_name": None,
            "existing_invoice_number": None,
            "status": "clear",
        }


invoice_duplicate_service = InvoiceDuplicateService()
