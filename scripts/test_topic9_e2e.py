"""End-to-end integration test for invoice document processing."""

import hashlib
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from ledgererp_ai.db.session import SessionLocal
from ledgererp_ai.main import app
from ledgererp_ai.models.invoice import InvoiceDocument


PDF_PATH = Path(
    "data/synthetic/invoices/03_cedar_INV-1003.pdf"
)


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    print("\n========== TOPIC 9 E2E INTEGRATION TEST ==========\n")

    check(PDF_PATH.is_file(), f"Test PDF not found: {PDF_PATH}")

    # Calculate hash before uploading.
    file_content = PDF_PATH.read_bytes()
    file_hash = hashlib.sha256(file_content).hexdigest()

    # Never delete an existing database record during testing.
    db = SessionLocal()

    try:
        existing = db.scalar(
            select(InvoiceDocument).where(
                InvoiceDocument.file_hash == file_hash
            )
        )

        check(
            existing is None,
            "Test PDF already exists in database. Choose another test PDF.",
        )
    finally:
        db.close()

    invoice_id = None
    stored_file = Path("data/uploads") / f"{file_hash}.pdf"

    with TestClient(app) as client:
        try:
            # 1. Upload PDF.
            with PDF_PATH.open("rb") as pdf:
                response = client.post(
                    "/api/v1/invoices/upload",
                    files={
                        "file": (
                            PDF_PATH.name,
                            pdf,
                            "application/pdf",
                        )
                    },
                )

            check(
                response.status_code == 201,
                f"PDF upload failed: {response.text}",
            )

            upload_data = response.json()

            check(
                upload_data["file_hash"] == file_hash,
                "Uploaded file hash mismatch",
            )

            check(
                upload_data["duplicate"] is False,
                "New PDF unexpectedly detected as duplicate",
            )

            print("[PASS] PDF upload")

            # 2. Persist: internally executes extraction,
            # LangChain processing, Groq extraction,
            # financial validation and duplicate detection.
            response = client.post(
                f"/api/v1/invoices/persist/{file_hash}"
            )

            check(
                response.status_code == 201,
                f"Invoice persistence failed: {response.text}",
            )

            result = response.json()
            invoice_id = result["invoice_id"]

            check(result["file_hash"] == file_hash, "Hash mismatch")
            check(result["invoice_id"] is not None, "Invoice ID missing")
            check(
                result["validation_status"] in ("valid", "needs_review"),
                "Unexpected validation status",
            )

            print("[PASS] AI extraction and financial validation")
            print("[PASS] Duplicate check before persistence")
            print("[PASS] PostgreSQL persistence")

            # 3. Read persisted invoice through API.
            response = client.get(
                f"/api/v1/invoices/{invoice_id}"
            )

            check(
                response.status_code == 200,
                "Saved invoice could not be retrieved",
            )

            saved_data = response.json()

            check(
                saved_data["file_hash"] == file_hash,
                "Retrieved invoice hash mismatch",
            )

            print("[PASS] Saved invoice retrieval")

            # 4. Check duplicate using duplicate detection endpoint.
            response = client.post(
                f"/api/v1/invoices/check-duplicate/{file_hash}"
            )

            check(
                response.status_code == 200,
                f"Duplicate check failed: {response.text}",
            )

            duplicate_result = response.json()

            check(
                duplicate_result["duplicate"] is True,
                "Saved invoice was not detected as duplicate",
            )

            check(
                duplicate_result["duplicate_type"] == "DUPLICATE_FILE",
                "Expected file-level duplicate",
            )

            print("[PASS] File-level duplicate detection")

            # 5. Attempt persistence again.
            response = client.post(
                f"/api/v1/invoices/persist/{file_hash}"
            )

            check(
                response.status_code == 409,
                "Repeated persistence should return HTTP 409",
            )

            print("[PASS] Repeated persistence blocked (409)")

            # 6. Upload same PDF again.
            with PDF_PATH.open("rb") as pdf:
                response = client.post(
                    "/api/v1/invoices/upload",
                    files={
                        "file": (
                            PDF_PATH.name,
                            pdf,
                            "application/pdf",
                        )
                    },
                )

            check(response.status_code == 201, "Second upload failed")
            check(
                response.json()["duplicate"] is True,
                "Second upload was not detected as duplicate",
            )

            print("[PASS] Duplicate PDF upload detection")

            # 7. Reject invalid PDF content.
            response = client.post(
                "/api/v1/invoices/upload",
                files={
                    "file": (
                        "invalid.pdf",
                        b"This is not a PDF document",
                        "application/pdf",
                    )
                },
            )

            check(
                response.status_code == 400,
                "Invalid PDF should return HTTP 400",
            )

            print("[PASS] Invalid PDF rejected")

            # 8. Verify database record directly.
            db = SessionLocal()

            try:
                saved_invoice = db.get(
                    InvoiceDocument,
                    invoice_id,
                )

                check(
                    saved_invoice is not None,
                    "Invoice missing from PostgreSQL",
                )

                check(
                    saved_invoice.file_hash == file_hash,
                    "Database file hash mismatch",
                )

                check(
                    saved_invoice.total_amount is not None,
                    "Invoice total missing from database",
                )

                print("[PASS] Direct PostgreSQL verification")
                print("Invoice ID:", saved_invoice.id)
                print("Supplier:", saved_invoice.supplier_name)
                print("Invoice Number:", saved_invoice.invoice_number)
                print("Total:", saved_invoice.total_amount)
                print("Status:", saved_invoice.extraction_status)

            finally:
                db.close()

            print("\n========== ALL TOPIC 9 TESTS PASSED ==========")

        finally:
            # Remove only this test's database record and uploaded PDF.
            db = SessionLocal()

            try:
                test_invoice = db.scalar(
                    select(InvoiceDocument).where(
                        InvoiceDocument.file_hash == file_hash
                    )
                )

                if test_invoice is not None:
                    db.delete(test_invoice)
                    db.commit()
                    print("[CLEANUP] Temporary database record removed")

            finally:
                db.close()

            if stored_file.exists():
                stored_file.unlink()
                print("[CLEANUP] Temporary uploaded PDF removed")


if __name__ == "__main__":
    main()
