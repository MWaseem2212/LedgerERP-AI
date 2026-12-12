from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ledgererp_ai.api.dependencies import get_db

from ledgererp_ai.api.schemas import (
    InvoiceCreate,
    InvoiceUpdate,
    InvoiceResponse,
)

from ledgererp_ai.services.invoice_service import InvoiceService


router = APIRouter(
    prefix="/invoices",
    tags=["Invoices"]
)

service = InvoiceService()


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