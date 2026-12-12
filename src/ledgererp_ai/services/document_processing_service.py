from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from ledgererp_ai.services.pdf_extraction_service import (
    pdf_extraction_service,
)


class DocumentProcessingService:
    """Convert extracted PDF pages into LangChain documents and chunks."""

    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=3000,
            chunk_overlap=300,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )

    def process(self, file_hash: str) -> dict:
        # Reuse Topic 3 extraction service.
        extraction = pdf_extraction_service.extract(file_hash)

        page_documents = []

        # Create one LangChain Document per PDF page.
        for page in extraction["pages"]:
            if not page["text"].strip():
                continue

            document = Document(
                page_content=page["text"],
                metadata={
                    "file_hash": extraction["file_hash"],
                    "source": str(
                        Path("data/uploads")
                        / f"{extraction['file_hash']}.pdf"
                    ),
                    "page_number": page["page_number"],
                    "document_type": "supplier_invoice",
                },
            )

            page_documents.append(document)

        if not page_documents:
            return {
                "message": "No document content available for processing",
                "file_hash": extraction["file_hash"],
                "page_count": extraction["page_count"],
                "chunk_count": 0,
                "chunks": [],
                "status": "empty",
            }

        # Split documents while preserving their metadata.
        split_documents = self.text_splitter.split_documents(
            page_documents
        )

        chunks = []

        for index, document in enumerate(split_documents, start=1):
            metadata = dict(document.metadata)
            metadata["chunk_index"] = index

            chunks.append({
                "chunk_index": index,
                "page_number": metadata["page_number"],
                "content": document.page_content,
                "character_count": len(document.page_content),
                "metadata": metadata,
            })

        return {
            "message": "LangChain document processing completed",
            "file_hash": extraction["file_hash"],
            "page_count": extraction["page_count"],
            "chunk_count": len(chunks),
            "chunks": chunks,
            "status": "processed",
        }


document_processing_service = DocumentProcessingService()
