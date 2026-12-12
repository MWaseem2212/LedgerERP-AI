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


class InvoiceUploadResponse(BaseModel):
    message: str
    original_filename: str
    stored_filename: str
    file_hash: str
    file_size: int
    duplicate: bool
    status: str


class PDFPageText(BaseModel):
    page_number: int
    text: str
    character_count: int


class PDFExtractionResponse(BaseModel):
    message: str
    file_hash: str
    page_count: int
    character_count: int
    extracted_text: str
    pages: list[PDFPageText]
    status: str


class DocumentChunkResponse(BaseModel):
    chunk_index: int
    page_number: int
    content: str
    character_count: int
    metadata: dict


class DocumentProcessingResponse(BaseModel):
    message: str
    file_hash: str
    page_count: int
    chunk_count: int
    chunks: list[DocumentChunkResponse]
    status: str



class InvoiceLineItemExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str = Field(
        description="Description of the purchased product or service."
    )
    quantity: float | None = Field(
        description="Quantity mentioned on the invoice, or null if missing."
    )
    unit_price: float | None = Field(
        description="Price per unit, or null if missing."
    )
    line_total: float | None = Field(
        description="Total amount for this line item, or null if missing."
    )


class InvoiceExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supplier_name: str | None = Field(
        description="Supplier or vendor name."
    )
    supplier_ntn: str | None = Field(
        description="Supplier NTN or tax registration number."
    )
    invoice_number: str | None = Field(
        description="Supplier's invoice reference number."
    )
    invoice_date: str | None = Field(
        description="Invoice date in YYYY-MM-DD format, or null."
    )
    due_date: str | None = Field(
        description="Payment due date in YYYY-MM-DD format, or null."
    )
    currency: str | None = Field(
        description="Invoice currency code, such as PKR."
    )
    subtotal: float | None = Field(
        description="Invoice subtotal before taxes."
    )
    tax_rate_percent: float | None = Field(
        description="Tax percentage, such as 17, or null."
    )
    tax_amount: float | None = Field(
        description="Total tax amount."
    )
    grand_total: float | None = Field(
        description="Final invoice amount including taxes."
    )
    line_items: list[InvoiceLineItemExtraction] = Field(
        description="All purchased products or services listed on the invoice."
    )


class InvoiceAIExtractionResponse(BaseModel):
    file_hash: str
    status: str
    extraction: InvoiceExtraction


class FinancialCheck(BaseModel):
    check_name: str
    passed: bool
    expected: str | None = None
    actual: str | None = None
    message: str


class InvoiceValidationResponse(BaseModel):
    file_hash: str
    supplier_name: str | None
    invoice_number: str | None
    validation_status: str
    is_valid: bool
    errors: list[str]
    warnings: list[str]
    checks: list[FinancialCheck]


class InvoiceDuplicateResponse(BaseModel):
    file_hash: str
    duplicate: bool
    duplicate_type: str
    message: str
    existing_invoice_id: int | None
    existing_supplier_name: str | None
    existing_invoice_number: str | None
    status: str


class InvoicePersistenceResponse(BaseModel):
    message: str
    invoice_id: int
    supplier_name: str
    invoice_number: str
    invoice_date: date | None
    due_date: date | None
    currency: str
    subtotal: Decimal | None
    tax_amount: Decimal | None
    total_amount: Decimal | None
    file_hash: str
    extraction_status: str
    validation_status: str
    warnings: list[str]
