
import re
from pathlib import Path

from fastapi import HTTPException
from langchain_community.document_loaders import PyMuPDFLoader

UPLOAD_DIRECTORY = Path("data/uploads")


class PDFExtractionService:
    """Extract page-wise text from uploaded PDFs using LangChain."""

    def extract(self, file_hash: str) -> dict:
        # Validate hash before constructing the file path.
        if not re.fullmatch(r"[a-fA-F0-9]{64}", file_hash):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file hash",
            )

        file_hash = file_hash.lower()
        file_path = UPLOAD_DIRECTORY / f"{file_hash}.pdf"

        if not file_path.is_file():
            raise HTTPException(
                status_code=404,
                detail="Uploaded PDF not found",
            )

        try:
            loader = PyMuPDFLoader(str(file_path))
            documents = loader.load()
        except Exception as exc:
            raise HTTPException(
                status_code=422,
                detail="Unable to read PDF document",
            ) from exc

        pages = []
        combined_text = []

        for page_number, document in enumerate(documents, start=1):
            page_text = document.page_content.strip()

            pages.append({
                "page_number": page_number,
                "text": page_text,
                "character_count": len(page_text),
            })

            if page_text:
                combined_text.append(page_text)

        extracted_text = "\n\n".join(combined_text)

        if not extracted_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No readable text found. This PDF may require OCR.",
            )

        return {
            "message": "PDF text extracted successfully",
            "file_hash": file_hash,
            "page_count": len(documents),
            "character_count": len(extracted_text),
            "extracted_text": extracted_text,
            "pages": pages,
            "status": "extracted",
        }


pdf_extraction_service = PDFExtractionService()
