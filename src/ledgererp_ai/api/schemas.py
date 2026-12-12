from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


# -------------------------
# Invoice Schemas
# -------------------------

class InvoiceCreate(BaseModel):
    supplier_name: str
    invoice_number: str
    invoice_date: date
    due_date: date

    currency: str = "PKR"

    subtotal: Decimal = Field(ge=0)
    tax_amount: Decimal = Field(default=Decimal("0"), ge=0)
    total_amount: Decimal = Field(ge=0)

    source_file: str | None = None
    file_hash: str | None = None
    extraction_status: str = "pending"


class InvoiceUpdate(BaseModel):
    supplier_name: str | None = None
    invoice_number: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None

    currency: str | None = None

    subtotal: Decimal | None = Field(default=None, ge=0)
    tax_amount: Decimal | None = Field(default=None, ge=0)
    total_amount: Decimal | None = Field(default=None, ge=0)

    source_file: str | None = None
    file_hash: str | None = None
    extraction_status: str | None = None


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    supplier_name: str
    invoice_number: str
    invoice_date: date
    due_date: date

    currency: str

    subtotal: Decimal
    tax_amount: Decimal
    total_amount: Decimal

    source_file: str | None = None
    file_hash: str | None = None
    extraction_status: str


# -------------------------
# Bank Transaction Schemas
# -------------------------

class BankTransactionCreate(BaseModel):
    transaction_date: date
    description: str

    reference: str | None = None

    amount: Decimal
    currency: str = "PKR"

    external_transaction_id: str | None = None
    source_file: str | None = None

    import_status: str = "imported"


class BankTransactionUpdate(BaseModel):
    transaction_date: date | None = None
    description: str | None = None

    reference: str | None = None

    amount: Decimal | None = None
    currency: str | None = None

    external_transaction_id: str | None = None
    source_file: str | None = None

    import_status: str | None = None


class BankTransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transaction_date: date
    description: str

    reference: str | None = None

    amount: Decimal
    currency: str

    external_transaction_id: str | None = None
    source_file: str | None = None

    import_status: str