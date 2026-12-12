"""Backward-compatible CRUD functions; new code should use BankTransactionService."""

from typing import Any
from sqlalchemy.orm import Session
from ledgererp_ai.models.bank_transaction import BankTransaction
from ledgererp_ai.services.bank_transaction_service import BankTransactionService

_service = BankTransactionService()


def create_bank_transaction(db: Session, data: dict[str, Any]) -> BankTransaction:
    return _service.create_transaction(db, data)


def get_bank_transaction(db: Session, transaction_id: int) -> BankTransaction | None:
    return _service.get_transaction(db, transaction_id)


def list_bank_transactions(db: Session, *, skip: int = 0, limit: int = 100) -> list[BankTransaction]:
    return _service.list_transactions(db, skip=skip, limit=limit)


def update_bank_transaction(db: Session, transaction: BankTransaction, data: dict[str, Any]) -> BankTransaction:
    updated = _service.update_transaction(db, transaction.id, data)
    if updated is None:
        raise LookupError(f"BankTransaction {transaction.id} was not found")
    return updated


def delete_bank_transaction(db: Session, transaction: BankTransaction) -> None:
    _service.delete_transaction(db, transaction.id)
