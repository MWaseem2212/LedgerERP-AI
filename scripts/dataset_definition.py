"""
LedgerERP AI - Module 0: central synthetic dataset definition.

SINGLE SOURCE OF TRUTH. Every PDF, CSV row, ground-truth value, manifest entry
and seed payload is derived from the objects in this file. If a number must
change, change it HERE and re-run the generator - never edit generated files.

All money uses Decimal. All data is fictional. Currency: PKR.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

DATASET_VERSION = "1.0.0"
GENERATOR_VERSION = "1.0.0"

CENT = Decimal("0.01")
RUPEE = Decimal("1")
GST_RATE = Decimal("0.17")  # matches the existing ERPNext invoices (see README note)


def money(value) -> Decimal:
    """Convert to Decimal rounded to 2 places (half-up), never via float."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------------------
# Record status vocabulary (Existing vs Planned vs Needs seeding)
# ---------------------------------------------------------------------------
EXISTING = "EXISTING_IN_ERPNEXT"            # already created manually; never modify
PLANNED_SEED = "PLANNED_NEEDS_ERPNEXT_SEEDING"  # synthetic; seed_erpnext.py may create it (as Draft)
PLANNED_TEST_ONLY = "PLANNED_TEST_SPEC_DO_NOT_SEED"  # expected app behaviour; never seeded
NOT_IN_ERPNEXT = "NOT_IN_ERPNEXT_NEVER_SEED"  # e.g. unknown-supplier invoice (S9)

# ---------------------------------------------------------------------------
# Company (buyer) and suppliers - fictional contact details only
# ---------------------------------------------------------------------------
ERPNEXT_URL = "https://ledgererpai.m.frappe.cloud"  # documentation only; generator never connects

COMPANY = {
    "name": "LedgerERP Traders",
    "address": "Office 7, Example Business Centre, Gulberg III, Lahore, Punjab",
    "phone": "+92-42-0000-7000",
    "email": "accounts@ledgererp-traders.example",
    "ntn": "0000000-0",
    "currency": "PKR",
}

SUPPLIERS = {
    "apex": {
        "name": "Apex Office Supplies",
        "address": "Shop 12, Example Stationery Market, Urdu Bazar, Lahore",
        "phone": "+92-42-0000-1001",
        "email": "billing@apex-office.example",
        "ntn": "0000001-1",
        "in_erpnext": True,
    },
    "bluepeak": {
        "name": "BluePeak Logistics",
        "address": "Bay 4, Sample Freight Terminal, Korangi, Karachi",
        "phone": "+92-21-0000-2002",
        "email": "accounts@bluepeak-logistics.example",
        "ntn": "0000002-2",
        "in_erpnext": True,
    },
    "cedar": {
        "name": "Cedar Industrial Parts",
        "address": "Unit 9, Demo Industrial Estate, Sundar Road, Lahore",
        "phone": "+92-42-0000-3003",
        "email": "sales@cedar-parts.example",
        "ntn": "0000003-3",
        "in_erpnext": True,
    },
    "nova": {
        "name": "Nova Packaging",
        "address": "Plot 21, Example Packaging Zone, Faisalabad",
        "phone": "+92-41-0000-4004",
        "email": "invoices@nova-packaging.example",
        "ntn": "0000004-4",
        "in_erpnext": True,
    },
    "summit": {
        "name": "Summit IT Services",
        "address": "Floor 3, Sample Tech Tower, Blue Area, Islamabad",
        "phone": "+92-51-0000-5005",
        "email": "finance@summit-it.example",
        "ntn": "0000005-5",
        "in_erpnext": True,
    },
    # S9 - deliberately NOT an ERPNext supplier. Must never be auto-created.
    "zarghun": {
        "name": "Zarghun Chemical Works",
        "address": "Godown 3, Example Chemical Market, Sariab Road, Quetta",
        "phone": "+92-81-0000-6006",
        "email": "sales@zarghun-chem.example",
        "ntn": "0000006-6",
        "in_erpnext": False,
    },
}


# ---------------------------------------------------------------------------
# Invoices
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class LineItem:
    item_code: str
    description: str
    qty: Decimal
    rate: Decimal
    uom: str = "Nos"

    @property
    def amount(self) -> Decimal:
        return money(self.qty * self.rate)


@dataclass(frozen=True)
class Invoice:
    key: str
    supplier: str                 # key into SUPPLIERS
    bill_no: str                  # supplier invoice number
    posting_date: date
    bill_date: date
    due_date: date
    items: tuple
    record_status: str
    stated_total: Decimal         # the total the spec / business says it must be
    erpnext_id: str | None = None  # ONLY for records that really exist
    erpnext_status: str = "Unpaid (planned)"
    stated_outstanding: Decimal | None = None
    scenarios: tuple = ()
    notes: str = ""

    @property
    def supplier_name(self) -> str:
        return SUPPLIERS[self.supplier]["name"]

    @property
    def subtotal(self) -> Decimal:
        return money(sum((i.amount for i in self.items), Decimal("0")))

    @property
    def gst(self) -> Decimal:
        return money(self.subtotal * GST_RATE)

    @property
    def grand_total(self) -> Decimal:
        return money(self.subtotal + self.gst)

    @property
    def rounded_total(self) -> Decimal:
        # ERPNext-style rounding to the nearest whole rupee
        return self.grand_total.quantize(RUPEE, rounding=ROUND_HALF_UP).quantize(CENT)

    @property
    def rounding_adjustment(self) -> Decimal:
        return money(self.rounded_total - self.grand_total)


def _d(s: str) -> Decimal:
    return Decimal(s)


INVOICES: tuple[Invoice, ...] = (
    # ---------------- Existing ERPNext records (values preserved exactly) ----------------
    Invoice(
        key="E1", supplier="apex", bill_no="INV-1001",
        posting_date=date(2026, 12, 1), bill_date=date(2026, 12, 1), due_date=date(2026, 12, 15),
        items=(
            LineItem("A4-PAPER-REAM", "A4 Paper Ream (500 Sheets)", _d("10"), _d("4500")),
            LineItem("PRINTER-TONER", "Printer Toner Cartridge", _d("8"), _d("5000")),
            LineItem("BALLPOINT-PENS-BOX", "Ballpoint Pens (Box)", _d("20"), _d("500")),
            LineItem("STATIONERY-LOT", "Office Stationery Supply Lot", _d("1"), _d("33205.13")),
        ),
        record_status=EXISTING, erpnext_id="ACC-PINV-2026-00001", erpnext_status="Unpaid",
        stated_total=_d("150000.00"), stated_outstanding=_d("150000.00"),
        scenarios=("S1", "S7"),
    ),
    Invoice(
        key="E2", supplier="bluepeak", bill_no="INV-1002",
        posting_date=date(2026, 12, 2), bill_date=date(2026, 12, 2), due_date=date(2026, 12, 17),
        items=(LineItem("LOGISTICS-SERVICE", "Logistics Service", _d("1"), _d("85470.08")),),
        record_status=EXISTING, erpnext_id="ACC-PINV-2026-00002", erpnext_status="Partly Paid",
        stated_total=_d("100000.00"), stated_outstanding=_d("60000.00"),
        scenarios=("S3",),
        notes="Grand total 99,999.99 + rounding adjustment 0.01 = rounded total 100,000.00. "
              "Bill no INV-1002 ALSO exists in Apex's own numbering (planned P1) - see S2.",
    ),
    Invoice(
        key="E3", supplier="cedar", bill_no="INV-1003",
        posting_date=date(2026, 12, 3), bill_date=date(2026, 12, 3), due_date=date(2026, 12, 18),
        items=(LineItem("BEARING-SET", "Industrial Bearing Set", _d("1"), _d("42735.04")),),
        record_status=EXISTING, erpnext_id="ACC-PINV-2026-00003", erpnext_status="Paid",
        stated_total=_d("50000.00"), stated_outstanding=_d("0.00"),
        scenarios=("S4",),
    ),
    # ---------------- Planned synthetic records (no ERPNext ID until seeded) ----------------
    Invoice(
        key="P1", supplier="apex", bill_no="INV-1002",
        posting_date=date(2026, 12, 4), bill_date=date(2026, 12, 4), due_date=date(2026, 12, 19),
        items=(
            LineItem("OFFICE-CHAIR-ERGO", "Ergonomic Office Chair", _d("4"), _d("12500")),
            LineItem("FILING-CABINET-4D", "Steel Filing Cabinet (4 Drawer)", _d("1"), _d("14102.56")),
        ),
        record_status=PLANNED_SEED, stated_total=_d("75000.00"), scenarios=("S2",),
        notes="Apex's OWN invoice series also uses INV-1002. Matching must be scoped by "
              "(supplier, bill_no); BluePeak's INV-1002 (ACC-PINV-2026-00002) must never be selected.",
    ),
    Invoice(
        key="P2", supplier="summit", bill_no="SIT-2026-0411",
        posting_date=date(2026, 12, 4), bill_date=date(2026, 12, 4), due_date=date(2026, 12, 19),
        items=(LineItem("NETWORK-SUPPORT-RETAINER", "Network Support Retainer - December", _d("1"), _d("21367.52")),),
        record_status=PLANNED_SEED, stated_total=_d("25000.00"), scenarios=("S13",),
    ),
    Invoice(
        key="P3", supplier="summit", bill_no="SIT-2026-0412",
        posting_date=date(2026, 12, 5), bill_date=date(2026, 12, 5), due_date=date(2026, 12, 20),
        items=(LineItem("FIREWALL-LICENSE-RENEWAL", "Firewall License Renewal (Annual)", _d("1"), _d("21367.52")),),
        record_status=PLANNED_SEED, stated_total=_d("25000.00"), scenarios=("S13",),
    ),
    Invoice(
        key="P4", supplier="nova", bill_no="NP-5521",
        posting_date=date(2026, 12, 3), bill_date=date(2026, 12, 3), due_date=date(2026, 12, 18),
        items=(
            LineItem("CARTON-LARGE", "Corrugated Shipping Box (Large)", _d("1000"), _d("32")),
            LineItem("BUBBLE-WRAP-ROLL", "Bubble Wrap Roll (100 m)", _d("20"), _d("400")),
        ),
        record_status=PLANNED_SEED, stated_total=_d("46800.00"), scenarios=("S6",),
    ),
    Invoice(
        key="P5", supplier="nova", bill_no="NP-5530",
        posting_date=date(2026, 12, 6), bill_date=date(2026, 12, 6), due_date=date(2026, 12, 21),
        items=(LineItem("CARTON-MEDIUM", "Corrugated Shipping Box (Medium)", _d("2000"), _d("25")),),
        record_status=PLANNED_SEED, stated_total=_d("58500.00"), scenarios=("S8",),
        notes="ERPNext value is 2,000 boxes. The PDF deliberately shows 2,200 boxes (S8).",
    ),
    Invoice(
        key="P6", supplier="cedar", bill_no="CIP-7781",
        posting_date=date(2026, 12, 4), bill_date=date(2026, 12, 4), due_date=date(2026, 12, 19),
        items=(
            LineItem("HYDRAULIC-HOSE-ASSY", "Hydraulic Hose Assembly", _d("6"), _d("3500")),
            LineItem("V-BELT-SET", "V-Belt Set", _d("12"), _d("750")),
        ),
        record_status=PLANNED_SEED, stated_total=_d("35100.00"), scenarios=("S11",),
    ),
    Invoice(
        key="P7", supplier="bluepeak", bill_no="BPL-3340",
        posting_date=date(2026, 12, 5), bill_date=date(2026, 12, 5), due_date=date(2026, 12, 20),
        items=(LineItem("FREIGHT-LHE-KHI", "Intercity Freight Lahore to Karachi", _d("1"), _d("20000")),),
        record_status=PLANNED_SEED, stated_total=_d("23400.00"), scenarios=("S10",),
    ),
    Invoice(
        key="P8", supplier="summit", bill_no="SIT-2026-0398",
        posting_date=date(2026, 12, 2), bill_date=date(2026, 12, 2), due_date=date(2026, 12, 17),
        items=(
            LineItem("LAPTOP-SERVICING", "Laptop Repair & Servicing", _d("5"), _d("8000")),
            LineItem("SSD-UPGRADE-500", "SSD Upgrade 500 GB", _d("5"), _d("6000")),
        ),
        record_status=PLANNED_SEED, stated_total=_d("81900.00"), scenarios=("S12",),
    ),
    Invoice(
        key="P9", supplier="apex", bill_no="INV-1004",
        posting_date=date(2026, 12, 8), bill_date=date(2026, 12, 8), due_date=date(2026, 12, 23),
        items=(
            LineItem("WHITEBOARD-MARKERS", "Whiteboard Markers (Box)", _d("25"), _d("600")),
            LineItem("DESK-ORGANIZER", "Desk Organizer", _d("20"), _d("500")),
        ),
        record_status=PLANNED_SEED, stated_total=_d("29250.00"),
        notes="Normal open invoice with no bank payment yet (background noise for the matcher).",
    ),
    Invoice(
        key="P10", supplier="bluepeak", bill_no="BPL-3355",
        posting_date=date(2026, 12, 7), bill_date=date(2026, 12, 7), due_date=date(2026, 12, 22),
        items=(LineItem("COURIER-PICKUP-LOCAL", "Local Courier Pickup", _d("20"), _d("500")),),
        record_status=PLANNED_SEED, stated_total=_d("11700.00"), scenarios=("EC1",),
        notes="Its PDF deliberately omits the grand total (extraction edge case EC1).",
    ),
)

# Invoice that must NEVER exist in ERPNext (S9 - unknown supplier). Not counted as a PI record.
EXTERNAL_INVOICES: tuple[Invoice, ...] = (
    Invoice(
        key="X1", supplier="zarghun", bill_no="ZCW-0091",
        posting_date=date(2026, 12, 5), bill_date=date(2026, 12, 5), due_date=date(2026, 12, 20),
        items=(LineItem("SOLVENT-20L", "Industrial Solvent (20 L Drum)", _d("5"), _d("7000")),),
        record_status=NOT_IN_ERPNEXT, stated_total=_d("40950.00"), scenarios=("S9",),
    ),
)

INV = {i.key: i for i in INVOICES + EXTERNAL_INVOICES}


# ---------------------------------------------------------------------------
# Payment Entries
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Payment:
    key: str
    supplier: str
    paid_amount: Decimal
    allocations: tuple  # ((invoice_key, Decimal amount), ...)
    reference_no: str
    record_status: str
    erpnext_id: str | None = None
    erpnext_status: str = "Not created"
    posting_date: date | None = None  # None = not provided; confirm in ERPNext
    scenario: str = ""
    notes: str = ""

    @property
    def allocated_amount(self) -> Decimal:
        return money(sum((a for _, a in self.allocations), Decimal("0")))

    @property
    def unallocated_amount(self) -> Decimal:
        return money(self.paid_amount - self.allocated_amount)


PAYMENTS: tuple[Payment, ...] = (
    Payment(
        key="EP1", supplier="bluepeak", paid_amount=_d("40000.00"),
        allocations=(("E2", _d("40000.00")),), reference_no="BP-INV1002-PARTIAL-01",
        record_status=EXISTING, erpnext_id="ACC-PAY-2026-00001", erpnext_status="Submitted",
        scenario="S3", notes="Posting date not given in the spec - confirm in ERPNext.",
    ),
    Payment(
        key="EP2", supplier="cedar", paid_amount=_d("55000.00"),
        allocations=(("E3", _d("50000.00")),), reference_no="CED-INV1003-OVERPAY-01",
        record_status=EXISTING, erpnext_id="ACC-PAY-2026-00002", erpnext_status="Submitted",
        scenario="S4", notes="PKR 5,000 unallocated (advance). Posting date not given - confirm in ERPNext.",
    ),
    Payment(
        key="PP3", supplier="apex", paid_amount=_d("150000.00"),
        allocations=(("E1", _d("150000.00")),), reference_no="INV-1001",
        record_status=PLANNED_TEST_ONLY, erpnext_status="Proposal pending human approval",
        posting_date=date(2026, 12, 7), scenario="S1",
    ),
    Payment(
        key="PP4", supplier="cedar", paid_amount=_d("35100.00"),
        allocations=(("P6", _d("35100.00")),), reference_no="CIP-7781",
        record_status=PLANNED_TEST_ONLY, erpnext_status="Expected exactly once after approval (test spec)",
        posting_date=date(2026, 12, 8), scenario="S11",
    ),
    Payment(
        key="PP5", supplier="summit", paid_amount=_d("81900.00"),
        allocations=(("P8", _d("81900.00")),), reference_no="SIT-2026-0398",
        record_status=PLANNED_TEST_ONLY, erpnext_status="Write-back attempt fails (simulated API outage)",
        posting_date=date(2026, 12, 9), scenario="S12",
    ),
)

PAY = {p.key: p for p in PAYMENTS}


# ---------------------------------------------------------------------------
# PDF fixtures (10 files)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class PdfFixture:
    filename: str
    invoice_key: str
    layout: str                     # classic | band | compact
    variant: str = "normal"         # normal | supplier_spelling | missing_total | amount_discrepancy | exact_copy
    supplier_display_name: str | None = None
    item_overrides: tuple | None = None  # replacement items printed on the PDF (S8)
    copy_of: str | None = None
    scenario: str = ""


PDF_FIXTURES: tuple[PdfFixture, ...] = (
    PdfFixture("01_apex_INV-1001.pdf", "E1", "classic", scenario="S1"),
    PdfFixture("02_bluepeak_INV-1002.pdf", "E2", "band", scenario="S3"),
    PdfFixture("03_cedar_INV-1003.pdf", "E3", "compact", scenario="S4"),
    PdfFixture("04_apex_INV-1002_spelling_variant.pdf", "P1", "band", variant="supplier_spelling",
               supplier_display_name="APEX OFC. SUPPLIES (PVT) LTD", scenario="S2"),
    PdfFixture("05_nova_NP-5521.pdf", "P4", "classic", scenario="S6"),
    PdfFixture("06_nova_NP-5521_reupload.pdf", "P4", "classic", variant="exact_copy",
               copy_of="05_nova_NP-5521.pdf", scenario="S6"),
    PdfFixture("07_nova_NP-5530_amount_discrepancy.pdf", "P5", "classic", variant="amount_discrepancy",
               item_overrides=(LineItem("CARTON-MEDIUM", "Corrugated Shipping Box (Medium)", _d("2200"), _d("25")),),
               scenario="S8"),
    PdfFixture("08_zarghun_ZCW-0091_unknown_supplier.pdf", "X1", "compact", scenario="S9"),
    PdfFixture("09_cedar_CIP-7781.pdf", "P6", "compact", scenario="S11"),
    PdfFixture("10_bluepeak_BPL-3355_missing_total.pdf", "P10", "band", variant="missing_total", scenario="EC1"),
)


# ---------------------------------------------------------------------------
# Bank statement (fictional bank, company is the account holder)
# Supplier payments are DEBITS (money leaves our account).
# ---------------------------------------------------------------------------
BANK = {
    "bank_name": "Example Commercial Bank Ltd (fictional)",
    "account_title": "LedgerERP Traders",
    "account_number_masked": "XXXX-XXXX-0000",
    "statement_period": "2026-12-01 to 2026-12-10",
    "opening_balance": _d("2500000.00"),
}

MAIN_CSV = "bank_statement_2026-12.csv"
DUPLICATE_CSV = "bank_statement_2026-12_reupload.csv"  # byte-identical copy (S7)
CSV_COLUMNS = ("transaction_date", "value_date", "description", "reference", "debit", "credit", "balance")


@dataclass(frozen=True)
class BankTxn:
    txn_id: str          # internal fixture id, NOT a CSV column
    transaction_date: date
    value_date: date
    description: str     # raw, never normalised in the CSV
    reference: str
    debit: Decimal | None = None
    credit: Decimal | None = None
    scenario: str = ""
    duplicate_of: str | None = None  # deliberate exported duplicate row (S7)

    @property
    def amount(self) -> Decimal:
        return self.debit if self.debit is not None else self.credit


def _dt(day: int) -> date:
    return date(2026, 12, day)


BANK_TXNS: tuple[BankTxn, ...] = (
    BankTxn("T01", _dt(1), _dt(1), "IBFT INWARD MEHRAN ENTERPRISES CUST RCPT", "CR-881201", credit=_d("850000.00"), scenario="NOISE"),
    BankTxn("T02", _dt(2), _dt(2), "BANK CHARGES SMS ALERT & SERVICE FEE NOV", "BC-NOV26", debit=_d("4500.00"), scenario="NOISE"),
    BankTxn("T03", _dt(3), _dt(3), "PAYROLL TRANSFER STAFF SALARIES NOV", "PAY-NOV26", debit=_d("320000.00"), scenario="NOISE"),
    BankTxn("T04", _dt(5), _dt(5), "IBFT OUTWARD BLUEPEAK LOGISTICS PARTIAL PMT", "BP-INV1002-PARTIAL-01", debit=_d("40000.00"), scenario="S3"),
    BankTxn("T05", _dt(6), _dt(6), "IBFT OUTWARD CEDAR INDUSTRIAL PARTS", "CED-INV1003-OVERPAY-01", debit=_d("55000.00"), scenario="S4"),
    BankTxn("T06", _dt(7), _dt(7), "FUNDS TRANSFER APEX OFFICE SUPPLIES INV-1001", "INV-1001", debit=_d("150000.00"), scenario="S1"),
    BankTxn("T07", _dt(7), _dt(7), "FUNDS TRANSFER APEX OFFICE SUPPLIES INV-1001", "INV-1001", debit=_d("150000.00"), scenario="S7", duplicate_of="T06"),
    BankTxn("T08", _dt(7), _dt(8), "CASH DEPOSIT BR 0457 DEPOSITOR NOT IDENTIFIED", "CD-0457", credit=_d("20000.00"), scenario="S5"),
    BankTxn("T09", _dt(8), _dt(8), "APEX OFFC SUPPLIES INV 1002", "IBFT-778812", debit=_d("75000.00"), scenario="S2"),
    BankTxn("T10", _dt(8), _dt(8), "Summit payment", "IBFT-778930", debit=_d("25000.00"), scenario="S13"),
    BankTxn("T11", _dt(8), _dt(8), "IBFT OUTWARD CEDAR IND PARTS CIP-7781", "CIP-7781", debit=_d("35100.00"), scenario="S11"),
    BankTxn("T12", _dt(9), _dt(9), "IBFT OUTWARD BLUEPEAK LOGISTICS BPL-3340", "BPL-3340", debit=_d("23400.00"), scenario="S10"),
    BankTxn("T13", _dt(9), _dt(9), "IBFT OUTWARD SUMMIT IT SERVICES SIT-2026-0398", "SIT-2026-0398", debit=_d("81900.00"), scenario="S12"),
    BankTxn("T14", _dt(9), _dt(9), "UTILITY BILL PAYMENT ELECTRICITY DEC", "UB-77120", debit=_d("18650.00"), scenario="NOISE"),
    BankTxn("T15", _dt(10), _dt(10), "ATM CASH WITHDRAWAL PETTY CASH", "ATM-55102", debit=_d("2000.00"), scenario="NOISE"),
    BankTxn("T16", _dt(10), _dt(10), "IBFT INWARD QADRI AND SONS CUST RCPT", "CR-881210", credit=_d("120000.00"), scenario="NOISE"),
    BankTxn("T17", _dt(10), _dt(10), "SALES TAX CHALLAN PAYMENT DEC", "PSID-DEC26", debit=_d("9500.00"), scenario="NOISE"),
)

TXN = {t.txn_id: t for t in BANK_TXNS}


def running_balances() -> dict[str, Decimal]:
    """Balance after each row. A deliberate duplicate row repeats the original's
    balance (classic export glitch) and does not move the balance."""
    bal = BANK["opening_balance"]
    out: dict[str, Decimal] = {}
    for t in BANK_TXNS:
        if t.duplicate_of:
            out[t.txn_id] = out[t.duplicate_of]
            continue
        bal = money(bal - (t.debit or 0) + (t.credit or 0))
        out[t.txn_id] = bal
    return out


# ---------------------------------------------------------------------------
# Scenarios S1-S13 (+ EC1 extraction edge case). Ground truth is built from these.
# ---------------------------------------------------------------------------
Z = Decimal("0.00")

SCENARIOS: tuple[dict, ...] = (
    dict(scenario_id="S1", scenario_name="Exact Match", invoice_key="E1", txn_id="T06",
         expected_amount=INV["E1"].rounded_total, expected_allocated_amount=INV["E1"].rounded_total,
         expected_unallocated_amount=Z, expected_outstanding_amount=INV["E1"].rounded_total,
         outstanding_if_approved=Z,
         expected_classification="EXACT_MATCH", expected_match_type="REFERENCE_AND_AMOUNT",
         expected_confidence="HIGH", expected_review_required=True, expected_writeback_allowed=True,
         writeback_condition="AFTER_HUMAN_APPROVAL", expected_payment_entries_created=0,
         expected_final_status="PROPOSAL_PENDING_APPROVAL",
         explanation="Bank reference INV-1001 and amount 150,000.00 match Apex invoice ACC-PINV-2026-00001 "
                     "exactly. The system only PROPOSES a Payment Entry; nothing is written until a human approves."),
    dict(scenario_id="S2", scenario_name="Supplier Description Variation", invoice_key="P1", txn_id="T09",
         expected_amount=INV["P1"].rounded_total, expected_allocated_amount=INV["P1"].rounded_total,
         expected_unallocated_amount=Z, expected_outstanding_amount=INV["P1"].rounded_total,
         outstanding_if_approved=Z,
         expected_classification="FUZZY_MATCH", expected_match_type="FUZZY_SUPPLIER_THEN_SUPPLIER_SCOPED_REFERENCE",
         expected_confidence="MEDIUM", expected_review_required=True, expected_writeback_allowed=True,
         writeback_condition="AFTER_P1_IS_SEEDED_AND_HUMAN_APPROVAL", expected_payment_entries_created=0,
         expected_final_status="PROPOSAL_PENDING_APPROVAL",
         must_not_match=["ACC-PINV-2026-00002 (BluePeak Logistics, bill no INV-1002)"],
         explanation="'APEX OFFC SUPPLIES' fuzzy-matches supplier Apex Office Supplies. 'INV 1002' normalises to "
                     "INV-1002, but the existing ERPNext INV-1002 belongs to BluePeak Logistics. CONFLICT RESOLUTION: "
                     "resolve the supplier first, then look up the bill number ONLY among that supplier's invoices. "
                     "A separate planned Apex invoice (Apex's own INV-1002, PKR 75,000, no ERPNext ID until seeded) is "
                     "the correct candidate. If the Apex invoice did not exist, the result must be UNMATCHED/REVIEW, "
                     "never the BluePeak invoice. Review evidence: supplier similarity score, normalised reference, "
                     "amount equality, and the rejected cross-supplier candidate."),
    dict(scenario_id="S3", scenario_name="Partial Payment", invoice_key="E2", txn_id="T04",
         expected_amount=PAY["EP1"].paid_amount, expected_allocated_amount=PAY["EP1"].allocated_amount,
         expected_unallocated_amount=PAY["EP1"].unallocated_amount,
         expected_outstanding_amount=INV["E2"].stated_outstanding, outstanding_if_approved=INV["E2"].stated_outstanding,
         expected_classification="UNDERPAYMENT", expected_match_type="REFERENCE_PARTIAL_AMOUNT",
         expected_confidence="HIGH", expected_review_required=True, expected_writeback_allowed=False,
         writeback_condition="ALREADY_RECORDED_AS_ACC-PAY-2026-00001", expected_payment_entries_created=0,
         expected_final_status="RECONCILED_TO_EXISTING_PAYMENT",
         explanation="Invoice rounded total 100,000.00; bank debit 40,000.00 equals existing Payment Entry "
                     "ACC-PAY-2026-00001. Outstanding 60,000.00. The bank line must be linked to the existing payment, "
                     "never used to create a second Payment Entry."),
    dict(scenario_id="S4", scenario_name="Overpayment", invoice_key="E3", txn_id="T05",
         expected_amount=PAY["EP2"].paid_amount, expected_allocated_amount=PAY["EP2"].allocated_amount,
         expected_unallocated_amount=PAY["EP2"].unallocated_amount,
         expected_outstanding_amount=INV["E3"].stated_outstanding, outstanding_if_approved=INV["E3"].stated_outstanding,
         expected_classification="OVERPAYMENT", expected_match_type="REFERENCE_OVER_AMOUNT",
         expected_confidence="HIGH", expected_review_required=True, expected_writeback_allowed=False,
         writeback_condition="ALREADY_RECORDED_AS_ACC-PAY-2026-00002", expected_payment_entries_created=0,
         expected_final_status="RECONCILED_TO_EXISTING_PAYMENT",
         explanation="Bank debit 55,000.00 against a 50,000.00 invoice. Existing ACC-PAY-2026-00002 allocates "
                     "50,000.00 and leaves 5,000.00 unallocated (supplier advance)."),
    dict(scenario_id="S5", scenario_name="Unmatched Transaction", invoice_key=None, txn_id="T08",
         expected_amount=TXN["T08"].amount, expected_allocated_amount=Z,
         expected_unallocated_amount=TXN["T08"].amount, expected_outstanding_amount=None, outstanding_if_approved=None,
         expected_classification="UNMATCHED_PAYMENT", expected_match_type="NONE",
         expected_confidence="NONE", expected_review_required=True, expected_writeback_allowed=False,
         writeback_condition="NEVER", expected_payment_entries_created=0, expected_final_status="NEEDS_INVESTIGATION",
         explanation="Bank CREDIT of 20,000.00 (cash deposit, depositor unidentified). No supplier, no reference and "
                     "no open invoice of that amount. Must not be force-matched."),
    dict(scenario_id="S6", scenario_name="Duplicate Supplier Invoice", invoice_key="P4", txn_id=None,
         expected_amount=INV["P4"].rounded_total, expected_allocated_amount=Z, expected_unallocated_amount=Z,
         expected_outstanding_amount=INV["P4"].rounded_total, outstanding_if_approved=None,
         expected_classification="DUPLICATE_INVOICE", expected_match_type="FILE_HASH_AND_SUPPLIER_INVOICE_NO",
         expected_confidence="HIGH", expected_review_required=True, expected_writeback_allowed=False,
         writeback_condition="NEVER", expected_payment_entries_created=0, expected_final_status="SECOND_UPLOAD_REJECTED",
         duplicate_files=["invoices/05_nova_NP-5521.pdf", "invoices/06_nova_NP-5521_reupload.pdf"],
         explanation="06 is a byte-identical re-upload of 05 (same SHA-256) and also has the same supplier + bill no "
                     "NP-5521. The second upload must be flagged, not processed again."),
    dict(scenario_id="S7", scenario_name="Duplicate Bank Transaction", invoice_key="E1", txn_id="T07",
         expected_amount=TXN["T07"].amount, expected_allocated_amount=Z, expected_unallocated_amount=Z,
         expected_outstanding_amount=INV["E1"].rounded_total, outstanding_if_approved=None,
         expected_classification="DUPLICATE_TRANSACTION", expected_match_type="FILE_HASH_AND_TRANSACTION_FINGERPRINT",
         expected_confidence="HIGH", expected_review_required=True, expected_writeback_allowed=False,
         writeback_condition="NEVER", expected_payment_entries_created=0, expected_final_status="DUPLICATE_IGNORED",
         duplicate_files=["bank_statements/" + MAIN_CSV, "bank_statements/" + DUPLICATE_CSV],
         explanation="Two layers: (a) row T07 is an exported duplicate of T06 - identical date, description, "
                     "reference, amount AND balance, so the transaction fingerprint repeats; (b) the reupload CSV "
                     "is byte-identical to the main CSV (same file hash). Neither may create a second proposal "
                     "for INV-1001."),
    dict(scenario_id="S8", scenario_name="Invoice Amount Discrepancy", invoice_key="P5", txn_id=None,
         expected_amount=INV["P5"].rounded_total, expected_allocated_amount=Z, expected_unallocated_amount=Z,
         expected_outstanding_amount=INV["P5"].rounded_total, outstanding_if_approved=None,
         expected_classification="AMOUNT_DISCREPANCY", expected_match_type="SUPPLIER_INVOICE_NO_AMOUNT_MISMATCH",
         expected_confidence="HIGH", expected_review_required=True, expected_writeback_allowed=False,
         writeback_condition="NEVER", expected_payment_entries_created=0, expected_final_status="MANUAL_REVIEW",
         explanation="PDF prints 2,200 boxes (total 64,350.00) but ERPNext NP-5530 has 2,000 boxes (58,500.00). "
                     "Difference 5,850.00. Flag for manual review; do not change either side automatically."),
    dict(scenario_id="S9", scenario_name="Unknown Supplier", invoice_key="X1", txn_id=None,
         expected_amount=INV["X1"].rounded_total, expected_allocated_amount=Z, expected_unallocated_amount=Z,
         expected_outstanding_amount=None, outstanding_if_approved=None,
         expected_classification="UNKNOWN_SUPPLIER", expected_match_type="SUPPLIER_NOT_FOUND",
         expected_confidence="HIGH", expected_review_required=True, expected_writeback_allowed=False,
         writeback_condition="NEVER_CREATE_SUPPLIER_AUTOMATICALLY", expected_payment_entries_created=0,
         expected_final_status="MANUAL_REVIEW",
         explanation="Zarghun Chemical Works is not an ERPNext supplier. The system must stop and ask a human; "
                     "it must never create the supplier or the invoice on its own."),
    dict(scenario_id="S10", scenario_name="Rejected Approval", invoice_key="P7", txn_id="T12",
         expected_amount=INV["P7"].rounded_total, expected_allocated_amount=INV["P7"].rounded_total,
         expected_unallocated_amount=Z, expected_outstanding_amount=INV["P7"].rounded_total, outstanding_if_approved=Z,
         expected_classification="EXACT_MATCH", expected_match_type="REFERENCE_AND_AMOUNT",
         expected_confidence="HIGH", expected_review_required=True, expected_writeback_allowed=False,
         writeback_condition="APPROVER_REJECTED", expected_payment_entries_created=0,
         expected_final_status="REJECTED",
         rejection_reason="Goods received note for this freight job is not yet verified.",
         explanation="The match itself is clean, but the approver rejects it with a reason. The rejection and "
                     "reason are logged; ERPNext is not touched and the invoice stays open."),
    dict(scenario_id="S11", scenario_name="Successful Approved Write-back", invoice_key="P6", txn_id="T11",
         expected_amount=INV["P6"].rounded_total, expected_allocated_amount=INV["P6"].rounded_total,
         expected_unallocated_amount=Z, expected_outstanding_amount=Z, outstanding_if_approved=Z,
         expected_classification="EXACT_MATCH", expected_match_type="REFERENCE_AND_AMOUNT",
         expected_confidence="HIGH", expected_review_required=True, expected_writeback_allowed=True,
         writeback_condition="APPROVED_BY_AUTHORIZED_HUMAN", expected_payment_entries_created=1,
         expected_final_status="WRITTEN_BACK",
         explanation="TEST SPECIFICATION ONLY (not executed here). After an authorised approval, exactly one "
                     "Payment Entry of 35,100.00 referencing CIP-7781 is created; invoice outstanding becomes 0.00."),
    dict(scenario_id="S12", scenario_name="ERPNext API Failure", invoice_key="P8", txn_id="T13",
         expected_amount=INV["P8"].rounded_total, expected_allocated_amount=INV["P8"].rounded_total,
         expected_unallocated_amount=Z, expected_outstanding_amount=INV["P8"].rounded_total, outstanding_if_approved=Z,
         expected_classification="EXACT_MATCH", expected_match_type="REFERENCE_AND_AMOUNT",
         expected_confidence="HIGH", expected_review_required=True, expected_writeback_allowed=True,
         writeback_condition="APPROVED_BUT_API_UNAVAILABLE", expected_payment_entries_created=0,
         expected_final_status="WRITEBACK_FAILED_RETRYABLE",
         failure_simulation={
             "attempts": [
                 {"attempt": 1, "result": "HTTP 503 Service Unavailable"},
                 {"attempt": 2, "result": "Timeout after 10s"},
                 {"attempt": 3, "result": "HTTP 503 Service Unavailable"},
             ],
             "max_attempts": 3,
             "backoff_seconds": [1, 2, 4],
             "idempotency_key": "ledgererp:writeback:SIT-2026-0398:T13",
             "rule": "Before every retry, query ERPNext for an existing Payment Entry with this reference. "
                     "If one exists (e.g. the timed-out request actually succeeded), stop - never create a second.",
         },
         explanation="Approved match, but ERPNext is unavailable. Bounded retry (max 3), then status "
                     "WRITEBACK_FAILED_RETRYABLE with zero Payment Entries created and no duplicates."),
    dict(scenario_id="S13", scenario_name="Ambiguous Payment", invoice_key=None, txn_id="T10",
         expected_amount=TXN["T10"].amount, expected_allocated_amount=Z,
         expected_unallocated_amount=TXN["T10"].amount, expected_outstanding_amount=INV["P2"].rounded_total,
         outstanding_if_approved=None,
         expected_classification="AMBIGUOUS_MATCH", expected_match_type="MULTIPLE_CANDIDATES",
         expected_confidence="LOW", expected_review_required=True, expected_writeback_allowed=False,
         writeback_condition="BLOCKED_UNTIL_HUMAN_PICKS_INVOICE", expected_payment_entries_created=0,
         expected_final_status="NEEDS_HUMAN_DECISION",
         candidate_invoices=["SIT-2026-0411", "SIT-2026-0412"],
         explanation="'Summit payment' with 25,000.00 fits two open Summit invoices of 25,000.00 each. The system "
                     "must not guess; a human chooses. Outstanding shown is per candidate invoice."),
)

EDGE_CASES: tuple[dict, ...] = (
    dict(case_id="EC1", case_name="Missing Total on PDF", invoice_key="P10",
         pdf="invoices/10_bluepeak_BPL-3355_missing_total.pdf",
         expected_flag="MISSING_TOTAL", erpnext_rounded_total=INV["P10"].rounded_total,
         explanation="The PDF shows items, subtotal and GST but no total payable. Extraction must flag the "
                     "missing field, may show a computed candidate, and must send it for review."),
)
