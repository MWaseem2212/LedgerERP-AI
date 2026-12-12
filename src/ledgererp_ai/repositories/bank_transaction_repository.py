"""Database persistence operations for BankTransaction."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ledgererp_ai.models.bank_transaction import BankTransaction


_ALLOWED_FIELDS = {
    "transaction_date",
    "description",
    "reference",
    "amount",
    "currency",
    "external_transaction_id",
    "source_file",
    "import_status",
}


def _validate_fields(data: dict[str, Any]) -> None:
    unknown = set(data) - _ALLOWED_FIELDS
    if unknown:
        raise ValueError(f"Unsupported BankTransaction fields: {sorted(unknown)}")


class BankTransactionRepository:
    """Contains SQLAlchemy operations only; no business workflow decisions."""

    def create(self, db: Session, data: dict[str, Any]) -> BankTransaction:
        _validate_fields(data)
        transaction = BankTransaction(**data)
        db.add(transaction)
        db.commit()
        db.refresh(transaction)
        return transaction

    def get_by_id(self, db: Session, transaction_id: int) -> BankTransaction | None:
        return db.get(BankTransaction, transaction_id)

    def list(self, db: Session, *, skip: int = 0, limit: int = 100) -> list[BankTransaction]:
        if skip < 0:
            raise ValueError("skip must be >= 0")
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        statement = select(BankTransaction).order_by(BankTransaction.id).offset(skip).limit(limit)
        return list(db.scalars(statement).all())

    def update(self, db: Session, transaction: BankTransaction, data: dict[str, Any]) -> BankTransaction:
        _validate_fields(data)
        for field, value in data.items():
            setattr(transaction, field, value)
        db.add(transaction)
        db.commit()
        db.refresh(transaction)
        return transaction

    def delete(self, db: Session, transaction: BankTransaction) -> None:
        db.delete(transaction)
        db.commit()
