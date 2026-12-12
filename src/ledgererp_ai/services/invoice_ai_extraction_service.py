from fastapi import HTTPException
from langchain_groq import ChatGroq

from ledgererp_ai.api.schemas import InvoiceExtraction
from ledgererp_ai.core.config import settings
from ledgererp_ai.services.document_processing_service import (
    document_processing_service,
)


SYSTEM_PROMPT = """
You are an expert financial document data extraction system.

Your task is to extract invoice information from supplier invoice text.

Rules:
1. Extract only information explicitly present in the document.
2. Never invent supplier details, dates, amounts, or line items.
3. Use null for missing or unreadable values.
4. Convert dates to YYYY-MM-DD format when unambiguous.
5. Preserve invoice numbers exactly as written.
6. Currency must be a standard currency code where identifiable.
7. Extract every visible invoice line item.
8. Do not calculate or guess missing totals.
9. Distinguish subtotal, tax amount, and grand total carefully.
10. Ignore buyer information when identifying the supplier.
11. Do not treat sample-document disclaimers as invoice fields.
12. Return only the requested structured extraction.
"""


class InvoiceAIExtractionService:
    """Extract structured invoice data using Groq and LangChain."""

    def __init__(self):
        self.model = ChatGroq(
            model=settings.groq_model,
            temperature=settings.groq_temperature,
            api_key=settings.groq_api_key,
        )

        self.structured_model = self.model.with_structured_output(
            InvoiceExtraction,
            method="json_schema",
            strict=True,
        )

    def extract(self, file_hash: str) -> dict:
        # Reuse the existing LangChain document processing pipeline.
        processed = document_processing_service.process(file_hash)

        if not processed["chunks"]:
            raise HTTPException(
                status_code=422,
                detail="No document content available for AI extraction",
            )

        invoice_text = "\n\n".join(
            chunk["content"] for chunk in processed["chunks"]
        )

        prompt = f"""
Extract all invoice fields from the following supplier invoice.

INVOICE DOCUMENT:

{invoice_text}
"""

        try:
            result = self.structured_model.invoke(
                [
                    ("system", SYSTEM_PROMPT),
                    ("human", prompt),
                ]
            )

            if not isinstance(result, InvoiceExtraction):
                raise ValueError("Unexpected structured output type")

            return {
                "file_hash": processed["file_hash"],
                "status": "extracted",
                "extraction": result.model_dump(),
            }

        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail="Groq invoice extraction failed. Check model configuration and API availability.",
            ) from exc


invoice_ai_extraction_service = InvoiceAIExtractionService()
