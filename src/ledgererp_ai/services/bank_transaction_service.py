"""Application-level operations for bank transactions."""

from typing import Any

from sqlalchemy.orm import Session

from ledgererp_ai.models.bank_transaction import BankTransaction
from ledgererp_ai.repositories.bank_transaction_repository import BankTransactionRepository


class BankTransactionService:
    """Coordinates bank-transaction use-cases and delegates persistence."""

    def __init__(self, repository: BankTransactionRepository | None = None) -> None:
        self.repository = repository or BankTransactionRepository()

    def create_transaction(self, db: Session, data: dict[str, Any]) -> BankTransaction:
        return self.repository.create(db, data)

    def get_transaction(self, db: Session, transaction_id: int) -> BankTransaction | None:
        return self.repository.get_by_id(db, transaction_id)

    def list_transactions(self, db: Session, *, skip: int = 0, limit: int = 100) -> list[BankTransaction]:
        return self.repository.list(db, skip=skip, limit=limit)

    def update_transaction(self, db: Session, transaction_id: int, data: dict[str, Any]) -> BankTransaction | None:
        transaction = self.repository.get_by_id(db, transaction_id)
        if transaction is None:
            return None
        return self.repository.update(db, transaction, data)

    def delete_transaction(self, db: Session, transaction_id: int) -> bool:
        transaction = self.repository.get_by_id(db, transaction_id)
        if transaction is None:
            return False
        self.repository.delete(db, transaction)
        return True
