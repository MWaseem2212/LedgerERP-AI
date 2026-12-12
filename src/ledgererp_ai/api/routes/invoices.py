from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from fastapi import UploadFile, File
from ledgererp_ai.api.schemas import InvoiceUploadResponse
from ledgererp_ai.services.invoice_upload_service import (
    invoice_upload_service,
)
from ledgererp_ai.api.schemas import PDFExtractionResponse
from ledgererp_ai.services.pdf_extraction_service import pdf_extraction_service
from ledgererp_ai.api.dependencies import get_db

from ledgererp_ai.api.schemas import (
    InvoiceCreate,
    InvoiceUpdate,
    InvoiceResponse,
)

from ledgererp_ai.api.schemas import DocumentProcessingResponse
from ledgererp_ai.services.document_processing_service import (
    document_processing_service,
)
from ledgererp_ai.services.invoice_service import InvoiceService
from ledgererp_ai.api.schemas import InvoiceAIExtractionResponse
from ledgererp_ai.services.invoice_ai_extraction_service import (
    invoice_ai_extraction_service,
)
from ledgererp_ai.api.schemas import InvoiceValidationResponse
from ledgererp_ai.services.invoice_validation_service import (
    invoice_validation_service,
)
from ledgererp_ai.api.schemas import InvoiceDuplicateResponse
from ledgererp_ai.services.invoice_duplicate_service import (
    invoice_duplicate_service,
)
from ledgererp_ai.api.schemas import InvoicePersistenceResponse

from ledgererp_ai.services.invoice_persistence_service import (
    invoice_persistence_service,
)

router = APIRouter(
    prefix="/invoices",
    tags=["Invoices"]
)

service = InvoiceService()


# UPLOAD INVOICE PDF
@router.post(
    "/upload",
    response_model=InvoiceUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_invoice_pdf(
    file: UploadFile = File(...),
):
    return await invoice_upload_service.upload(file)


@router.post(
    "/extract/{file_hash}",
    response_model=PDFExtractionResponse,
)
def extract_invoice_pdf(file_hash: str):
    return pdf_extraction_service.extract(file_hash)


# CREATE INVOICE
@router.post(
    "",
    response_model=InvoiceResponse,
    status_code=status.HTTP_201_CREATED
)
def create_invoice(
    payload: InvoiceCreate,
    db: Session = Depends(get_db)
):
    return service.create_invoice(
        db,
        payload.model_dump()
    )


# LIST INVOICES
@router.get(
    "",
    response_model=list[InvoiceResponse]
)
def list_invoices(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    return service.list_invoices(
        db,
        skip=skip,
        limit=limit
    )


# GET SINGLE INVOICE
@router.get(
    "/{invoice_id}",
    response_model=InvoiceResponse
)
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db)
):
    invoice = service.get_invoice(db, invoice_id)

    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice document not found"
        )

    return invoice


# UPDATE INVOICE
@router.patch(
    "/{invoice_id}",
    response_model=InvoiceResponse
)
def update_invoice(
    invoice_id: int,
    payload: InvoiceUpdate,
    db: Session = Depends(get_db)
):
    changes = payload.model_dump(
        exclude_unset=True,
        exclude_none=True
    )

    if not changes:
        raise HTTPException(
            status_code=400,
            detail="No update fields supplied"
        )

    invoice = service.update_invoice(
        db,
        invoice_id,
        changes
    )

    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice document not found"
        )

    return invoice


# DELETE INVOICE
@router.delete(
    "/{invoice_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_invoice(
    invoice_id: int,
    db: Session = Depends(get_db)
):
    deleted = service.delete_invoice(
        db,
        invoice_id
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Invoice document not found"
        )

    return None


@router.post(
    "/process/{file_hash}",
    response_model=DocumentProcessingResponse,
)
def process_invoice_document(file_hash: str):
    return document_processing_service.process(file_hash)


@router.post(
    "/extract-data/{file_hash}",
    response_model=InvoiceAIExtractionResponse,
)
def extract_invoice_data(file_hash: str):
    return invoice_ai_extraction_service.extract(file_hash)


@router.post(
    "/validate/{file_hash}",
    response_model=InvoiceValidationResponse,
)
def validate_invoice(file_hash: str):
    return invoice_validation_service.validate(file_hash)


@router.post(
    "/check-duplicate/{file_hash}",
    response_model=InvoiceDuplicateResponse,
)
def check_invoice_duplicate(
    file_hash: str,
    db: Session = Depends(get_db),
):
    return invoice_duplicate_service.detect(db, file_hash)


@router.post(
    "/persist/{file_hash}",
    response_model=InvoicePersistenceResponse,
    status_code=status.HTTP_201_CREATED,
)
def persist_invoice(
    file_hash: str,
    db: Session = Depends(get_db),
):
    return invoice_persistence_service.persist(
        db,
        file_hash,
    )
