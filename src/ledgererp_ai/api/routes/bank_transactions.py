from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ledgererp_ai.api.dependencies import get_db

from ledgererp_ai.api.schemas import (
    BankTransactionCreate,
    BankTransactionUpdate,
    BankTransactionResponse,
)

from ledgererp_ai.services.bank_transaction_service import (
    BankTransactionService
)


router = APIRouter(
    prefix="/bank-transactions",
    tags=["Bank Transactions"]
)

service = BankTransactionService()


# CREATE TRANSACTION
@router.post(
    "",
    response_model=BankTransactionResponse,
    status_code=status.HTTP_201_CREATED
)
def create_transaction(
    payload: BankTransactionCreate,
    db: Session = Depends(get_db)
):
    return service.create_transaction(
        db,
        payload.model_dump()
    )


# LIST TRANSACTIONS
@router.get(
    "",
    response_model=list[BankTransactionResponse]
)
def list_transactions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    return service.list_transactions(
        db,
        skip=skip,
        limit=limit
    )


# GET SINGLE TRANSACTION
@router.get(
    "/{transaction_id}",
    response_model=BankTransactionResponse
)
def get_transaction(
    transaction_id: int,
    db: Session = Depends(get_db)
):
    transaction = service.get_transaction(
        db,
        transaction_id
    )

    if transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Bank transaction not found"
        )

    return transaction


# UPDATE TRANSACTION
@router.patch(
    "/{transaction_id}",
    response_model=BankTransactionResponse
)
def update_transaction(
    transaction_id: int,
    payload: BankTransactionUpdate,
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

    transaction = service.update_transaction(
        db,
        transaction_id,
        changes
    )

    if transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Bank transaction not found"
        )

    return transaction


# DELETE TRANSACTION
@router.delete(
    "/{transaction_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db)
):
    deleted = service.delete_transaction(
        db,
        transaction_id
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Bank transaction not found"
        )

    return None