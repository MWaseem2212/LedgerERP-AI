import hashlib
from pathlib import Path

from fastapi import HTTPException, UploadFile, status


UPLOAD_DIRECTORY = Path("data/uploads")
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


class InvoiceUploadService:
    """Validates and stores uploaded invoice PDF documents."""

    async def upload(self, file: UploadFile) -> dict:
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Filename is required",
            )

        if Path(file.filename).suffix.lower() != ".pdf":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files are allowed",
            )

        content = await file.read(MAX_FILE_SIZE + 1)

        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty",
            )

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="PDF size must not exceed 10 MB",
            )

        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid PDF file",
            )

        file_hash = hashlib.sha256(content).hexdigest()

        UPLOAD_DIRECTORY.mkdir(parents=True, exist_ok=True)

        stored_path = UPLOAD_DIRECTORY / f"{file_hash}.pdf"

        try:
            # Exclusive creation prevents overwriting an existing file.
            with stored_path.open("xb") as uploaded_file:
                uploaded_file.write(content)

            duplicate = False

        except FileExistsError:
            duplicate = True

        return {
            "message": (
                "Duplicate PDF already uploaded"
                if duplicate
                else "Invoice PDF uploaded successfully"
            ),
            "original_filename": Path(file.filename).name,
            "stored_filename": stored_path.name,
            "file_hash": file_hash,
            "file_size": len(content),
            "duplicate": duplicate,
            "status": "uploaded",
        }


invoice_upload_service = InvoiceUploadService()
