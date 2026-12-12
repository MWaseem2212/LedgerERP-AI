"""
LedgerERP AI - Module 0: deterministic synthetic data generator.

Usage (from project root):
    uv run python scripts/generate_synthetic_data.py            # generate / regenerate
    uv run python scripts/generate_synthetic_data.py --out tmp  # generate into another root (used by validator)
    uv run python scripts/generate_synthetic_data.py --force    # allow replacing files this tool does not own

Never connects to ERPNext. Never runs the seed script.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from decimal import Decimal
from pathlib import Path

from reportlab import rl_config

rl_config.invariant = 1  # no timestamps / random IDs inside PDFs -> byte-identical re-runs

from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dataset_definition as ds  # noqa: E402

SYN_DIR = Path("data/synthetic")
INVOICE_DIR = SYN_DIR / "invoices"
BANK_DIR = SYN_DIR / "bank_statements"
MANIFEST = SYN_DIR / "seed_manifest.json"
GROUND_TRUTH = SYN_DIR / "ground_truth.json"
README = SYN_DIR / "README.md"
CATALOG = Path("docs/synthetic-data-catalog.md")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def pkr(x: Decimal) -> str:
    return f"{x:,.2f}"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def money_str(x):
    return None if x is None else f"{x:.2f}"


def txn_fingerprint(row: dict) -> str:
    """Stable fingerprint of one bank row. Description whitespace/case normalised.
    Balance is included: a real second payment changes the balance, an exported
    duplicate line does not."""
    desc = " ".join(row["description"].split()).upper()
    parts = [row["transaction_date"], row["value_date"], desc, row["reference"].strip().upper(),
             row["debit"] or "0.00", row["credit"] or "0.00", row["balance"]]
    return sha256_bytes("|".join(parts).encode("utf-8"))


# ---------------------------------------------------------------------------
# Validation of the definition itself (fails fast before writing anything)
# ---------------------------------------------------------------------------
def validate_definition() -> list[str]:
    errors = []
    for inv in ds.INVOICES + ds.EXTERNAL_INVOICES:
        if inv.subtotal + inv.gst + inv.rounding_adjustment != inv.rounded_total:
            errors.append(f"{inv.key}: subtotal + GST + adjustment != rounded total")
        if inv.rounded_total != inv.stated_total:
            errors.append(f"{inv.key}: computed {inv.rounded_total} != stated {inv.stated_total}")
        if not (inv.bill_date <= inv.due_date):
            errors.append(f"{inv.key}: due date before invoice date")
        if inv.record_status != ds.EXISTING and inv.erpnext_id:
            errors.append(f"{inv.key}: planned record must not have an invented ERPNext ID")
    # existing payments -> outstanding must equal stated
    for inv in ds.INVOICES:
        if inv.record_status != ds.EXISTING or inv.stated_outstanding is None:
            continue
        paid = sum((a for p in ds.PAYMENTS if p.record_status == ds.EXISTING
                    for k, a in p.allocations if k == inv.key), Decimal("0"))
        if ds.money(inv.rounded_total - paid) != inv.stated_outstanding:
            errors.append(f"{inv.key}: rounded total - allocations != stated outstanding")
    for p in ds.PAYMENTS:
        if p.allocated_amount > p.paid_amount:
            errors.append(f"{p.key}: allocated > paid")
        if p.record_status != ds.EXISTING and p.erpnext_id:
            errors.append(f"{p.key}: planned payment must not have an ERPNext ID")
    keys = [(i.supplier, i.bill_no) for i in ds.INVOICES]
    if len(keys) != len(set(keys)):
        errors.append("duplicate (supplier, bill_no) among ERPNext invoice records")
    if not 12 <= len(ds.INVOICES) <= 15:
        errors.append("need 12-15 purchase invoice records")
    if not 4 <= len(ds.PAYMENTS) <= 6:
        errors.append("need 4-6 payment records")
    if not 15 <= len(ds.BANK_TXNS) <= 20:
        errors.append("need 15-20 bank transactions")
    return errors


# ---------------------------------------------------------------------------
# PDF rendering (3 layouts)
# ---------------------------------------------------------------------------
STY = {
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=18, leading=22),
    "h1w": ParagraphStyle("h1w", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=colors.white),
    "n": ParagraphStyle("n", fontName="Helvetica", fontSize=9, leading=12),
    "nw": ParagraphStyle("nw", fontName="Helvetica", fontSize=9, leading=12, textColor=colors.white),
    "b": ParagraphStyle("b", fontName="Helvetica-Bold", fontSize=10, leading=13),
    "mono": ParagraphStyle("mono", fontName="Courier", fontSize=9, leading=11),
    "monob": ParagraphStyle("monob", fontName="Courier-Bold", fontSize=12, leading=15),
    "foot": ParagraphStyle("foot", fontName="Helvetica-Oblique", fontSize=7, leading=9, textColor=colors.grey),
}


def _pdf_numbers(fx: ds.PdfFixture):
    inv = ds.INV[fx.invoice_key]
    items = fx.item_overrides or inv.items
    subtotal = ds.money(sum((i.amount for i in items), Decimal("0")))
    gst = ds.money(subtotal * ds.GST_RATE)
    grand = ds.money(subtotal + gst)
    rounded = grand.quantize(Decimal("1")).quantize(ds.CENT)
    adj = ds.money(rounded - grand)
    return inv, items, subtotal, gst, adj, rounded


def _item_rows(items):
    rows = [["#", "Description", "Qty", "Unit Rate (PKR)", "Amount (PKR)"]]
    for n, it in enumerate(items, 1):
        rows.append([str(n), it.description, f"{it.qty:,}", pkr(it.rate), pkr(it.amount)])
    return rows


def _totals_rows(fx, subtotal, gst, adj, rounded):
    rows = [["Subtotal", pkr(subtotal)], ["GST @ 17%", pkr(gst)]]
    if adj != 0:
        rows.append(["Rounding Adjustment", pkr(adj)])
    if fx.variant == "missing_total":
        rows.append(["Total Payable (PKR)", ""])  # deliberately blank (EC1)
    else:
        rows.append(["Grand Total (PKR)", pkr(rounded)])
    return rows


def _footer(sup):
    return [
        Spacer(1, 8 * mm),
        Paragraph("Payment terms: as per due date above. Please quote the invoice number in the payment reference.", STY["n"]),
        Paragraph(f"Queries: {sup['email']} | {sup['phone']}", STY["n"]),
        Spacer(1, 6 * mm),
        Paragraph("SAMPLE DOCUMENT - fictional data generated for the LedgerERP AI portfolio project. Not a real invoice.", STY["foot"]),
    ]


def build_pdf_bytes(fx: ds.PdfFixture) -> bytes:
    inv, items, subtotal, gst, adj, rounded = _pdf_numbers(fx)
    sup = ds.SUPPLIERS[inv.supplier]
    sup_name = fx.supplier_display_name or sup["name"]
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm,
                            title=f"Invoice {inv.bill_no}", author=sup_name, invariant=1)
    W = A4[0] - 36 * mm
    meta = [["Invoice No", inv.bill_no], ["Invoice Date", inv.bill_date.isoformat()],
            ["Due Date", inv.due_date.isoformat()], ["Currency", "PKR"]]
    bill_to = (f"<b>Bill To</b><br/>{ds.COMPANY['name']}<br/>{ds.COMPANY['address']}<br/>"
               f"NTN: {ds.COMPANY['ntn']}")
    story = []

    if fx.layout == "classic":
        head = Table([[Paragraph(sup_name, STY["h1"]), Paragraph("SALES TAX INVOICE", STY["h1"])],
                      [Paragraph(f"{sup['address']}<br/>NTN: {sup['ntn']}", STY["n"]), ""]],
                     colWidths=[W * 0.6, W * 0.4])
        head.setStyle(TableStyle([("ALIGN", (1, 0), (1, 0), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        mt = Table(meta, colWidths=[30 * mm, 45 * mm])
        mt.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9)]))
        info = Table([[Paragraph(bill_to, STY["n"]), mt]], colWidths=[W - 75 * mm, 75 * mm])
        story += [head, Spacer(1, 6 * mm), info, Spacer(1, 6 * mm)]
        grid_style = [("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                      ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey)]
    elif fx.layout == "band":
        band = Table([[Paragraph(sup_name, STY["h1w"]), Paragraph("INVOICE", STY["h1w"])],
                      [Paragraph(f"{sup['address']} | NTN {sup['ntn']}", STY["nw"]), ""]],
                     colWidths=[W * 0.7, W * 0.3])
        band.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#1f3a5f")),
                                  ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                                  ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        meta_p = "<br/>".join(f"<b>{k}:</b> {v}" for k, v in meta)
        info = Table([[Paragraph(bill_to, STY["n"]), Paragraph(meta_p, STY["n"])]], colWidths=[W * 0.55, W * 0.45])
        story += [band, Spacer(1, 6 * mm), info, Spacer(1, 6 * mm)]
        grid_style = [("LINEBELOW", (0, 0), (-1, 0), 1, colors.HexColor("#1f3a5f")),
                      ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef2f7")])]
    else:  # compact
        story += [Paragraph(sup_name.upper(), STY["monob"]),
                  Paragraph(f"{sup['address']}<br/>NTN {sup['ntn']} | {sup['phone']}", STY["mono"]),
                  Spacer(1, 4 * mm),
                  Paragraph("<b>TAX INVOICE</b><br/>" + "<br/>".join(f"{k}: {v}" for k, v in meta), STY["mono"]),
                  Spacer(1, 3 * mm),
                  Paragraph(bill_to, STY["mono"]), Spacer(1, 5 * mm)]
        grid_style = [("LINEABOVE", (0, 0), (-1, 0), 0.8, colors.black),
                      ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.black),
                      ("FONTNAME", (0, 0), (-1, -1), "Courier")]

    it = Table(_item_rows(items), colWidths=[10 * mm, W - 100 * mm, 20 * mm, 35 * mm, 35 * mm], repeatRows=1)
    it.setStyle(TableStyle(grid_style + [("ALIGN", (2, 0), (-1, -1), "RIGHT"), ("FONTSIZE", (0, 0), (-1, -1), 9)]
                           + ([] if fx.layout == "compact" else [("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")])))
    tt = Table(_totals_rows(fx, subtotal, gst, adj, rounded), colWidths=[45 * mm, 35 * mm], hAlign="RIGHT")
    tt.setStyle(TableStyle([("ALIGN", (1, 0), (1, -1), "RIGHT"), ("FONTSIZE", (0, 0), (-1, -1), 9),
                            ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
                            ("FONTNAME", (0, -1), (-1, -1), "Courier-Bold" if fx.layout == "compact" else "Helvetica-Bold")]))
    story += [it, Spacer(1, 4 * mm), tt] + _footer(sup)
    doc.build(story)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# CSV
# ---------------------------------------------------------------------------
def bank_rows() -> list[dict]:
    bal = ds.running_balances()
    rows = []
    for t in ds.BANK_TXNS:
        rows.append({
            "transaction_date": t.transaction_date.isoformat(),
            "value_date": t.value_date.isoformat(),
            "description": t.description,
            "reference": t.reference,
            "debit": money_str(t.debit) or "",
            "credit": money_str(t.credit) or "",
            "balance": money_str(bal[t.txn_id]),
        })
    return rows


def build_csv_bytes(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=ds.CSV_COLUMNS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


# ---------------------------------------------------------------------------
# Ground truth, manifest, docs
# ---------------------------------------------------------------------------
def to_jsonable(o):
    if isinstance(o, Decimal):
        return f"{o:.2f}"
    if isinstance(o, dict):
        return {k: to_jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [to_jsonable(v) for v in o]
    return o


def dump_json(obj) -> bytes:
    return (json.dumps(to_jsonable(obj), indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def build_ground_truth(rows, fps, file_hashes) -> dict:
    txn_index = {t.txn_id: i for i, t in enumerate(ds.BANK_TXNS)}
    out = []
    for s in ds.SCENARIOS:
        inv = ds.INV.get(s["invoice_key"]) if s["invoice_key"] else None
        t = ds.TXN.get(s["txn_id"]) if s["txn_id"] else None
        rec = {
            "scenario_id": s["scenario_id"],
            "scenario_name": s["scenario_name"],
            "invoice_number": inv.bill_no if inv else None,
            "erpnext_invoice_id": inv.erpnext_id if inv else None,
            "invoice_record_status": inv.record_status if inv else None,
            "supplier": inv.supplier_name if inv else ("Summit IT Services" if s["scenario_id"] == "S13" else None),
            "bank_transaction_reference": t.reference if t else None,
            "bank_csv_row": (txn_index[t.txn_id] + 1) if t else None,
            "bank_transaction_fingerprint": fps[txn_index[t.txn_id]] if t else None,
        }
        for k in ("expected_amount", "expected_allocated_amount", "expected_unallocated_amount",
                  "expected_outstanding_amount", "outstanding_if_approved", "expected_classification",
                  "expected_match_type", "expected_confidence", "expected_review_required",
                  "expected_writeback_allowed", "writeback_condition", "expected_payment_entries_created",
                  "expected_final_status"):
            rec[k] = s.get(k)
        for extra in ("must_not_match", "duplicate_files", "rejection_reason", "failure_simulation", "candidate_invoices"):
            if extra in s:
                rec[extra] = s[extra]
        if "duplicate_files" in s:
            rec["duplicate_file_sha256"] = {f: file_hashes[f] for f in s["duplicate_files"]}
        rec["explanation"] = s["explanation"]
        out.append(rec)
    return {
        "dataset_version": ds.DATASET_VERSION,
        "currency": "PKR",
        "money_format": "Decimal values serialised as strings with exactly 2 decimals",
        "field_definitions": {
            "expected_amount": "Bank transaction amount, or the document amount when the scenario has no bank line.",
            "expected_allocated_amount": "Allocation the reconciliation PROPOSAL should contain (independent of approval).",
            "expected_unallocated_amount": "Bank amount minus proposed allocation.",
            "expected_outstanding_amount": "Invoice outstanding in ERPNext at the expected END of the scenario.",
            "outstanding_if_approved": "Outstanding if a human approves the proposal (null = not applicable).",
            "expected_writeback_allowed": "Whether an ERPNext Payment Entry may EVER be written for this scenario "
                                          "(always only after human approval). See writeback_condition.",
        },
        "scenarios": out,
        "edge_cases": [to_jsonable(e) for e in ds.EDGE_CASES],
    }


def logical_dataset_hash() -> str:
    """Hash of the definition content only (not file bytes). Same logical data -> same hash."""
    payload = {
        "invoices": [{**{k: getattr(i, k) for k in ("key", "supplier", "bill_no", "record_status", "erpnext_id")},
                      "dates": [i.posting_date.isoformat(), i.bill_date.isoformat(), i.due_date.isoformat()],
                      "items": [[x.item_code, x.description, str(x.qty), str(x.rate)] for x in i.items],
                      "rounded_total": str(i.rounded_total)} for i in ds.INVOICES + ds.EXTERNAL_INVOICES],
        "payments": [[p.key, p.supplier, str(p.paid_amount), [[k, str(a)] for k, a in p.allocations],
                      p.reference_no, p.record_status, p.erpnext_id] for p in ds.PAYMENTS],
        "bank": bank_rows(),
        "scenarios": to_jsonable(list(ds.SCENARIOS)),
    }
    return sha256_bytes(json.dumps(payload, sort_keys=True, default=str).encode("utf-8"))


def build_manifest(file_hashes: dict, fps: list[str]) -> dict:
    def inv_entry(i):
        return {"key": i.key, "supplier": i.supplier_name, "bill_no": i.bill_no, "erpnext_id": i.erpnext_id,
                "record_status": i.record_status, "erpnext_status": i.erpnext_status,
                "posting_date": i.posting_date.isoformat(), "due_date": i.due_date.isoformat(),
                "subtotal": i.subtotal, "gst": i.gst, "rounding_adjustment": i.rounding_adjustment,
                "rounded_total": i.rounded_total, "scenarios": list(i.scenarios)}
    return {
        "dataset_version": ds.DATASET_VERSION,
        "generator_version": ds.GENERATOR_VERSION,
        "note": "No timestamps on purpose: re-running must give identical bytes.",
        "erpnext": {"url": ds.ERPNEXT_URL, "company": ds.COMPANY["name"], "currency": "PKR",
                    "connected_during_generation": False},
        "logical_dataset_sha256": logical_dataset_hash(),
        "counts": {"purchase_invoices": len(ds.INVOICES), "external_invoices_not_in_erpnext": len(ds.EXTERNAL_INVOICES),
                   "payments": len(ds.PAYMENTS), "bank_transactions": len(ds.BANK_TXNS),
                   "pdf_files": len(ds.PDF_FIXTURES)},
        "records": {
            "existing_in_erpnext": {
                "purchase_invoices": [inv_entry(i) for i in ds.INVOICES if i.record_status == ds.EXISTING],
                "payments": [{"key": p.key, "erpnext_id": p.erpnext_id, "supplier": ds.SUPPLIERS[p.supplier]["name"],
                              "paid_amount": p.paid_amount, "allocated_amount": p.allocated_amount,
                              "unallocated_amount": p.unallocated_amount, "reference_no": p.reference_no,
                              "status": p.erpnext_status, "note": p.notes} for p in ds.PAYMENTS if p.record_status == ds.EXISTING],
            },
            "needs_erpnext_seeding": [inv_entry(i) for i in ds.INVOICES if i.record_status == ds.PLANNED_SEED],
            "planned_test_spec_never_seeded": [
                {"key": p.key, "supplier": ds.SUPPLIERS[p.supplier]["name"], "paid_amount": p.paid_amount,
                 "allocated_amount": p.allocated_amount, "reference_no": p.reference_no,
                 "scenario": p.scenario, "expected_state": p.erpnext_status}
                for p in ds.PAYMENTS if p.record_status == ds.PLANNED_TEST_ONLY],
            "never_in_erpnext": [inv_entry(i) for i in ds.EXTERNAL_INVOICES],
        },
        "bank_statement": {"file": "bank_statements/" + ds.MAIN_CSV, **{k: v for k, v in ds.BANK.items()},
                           "transaction_fingerprints": fps},
        "files": {k: file_hashes[k] for k in sorted(file_hashes)},
    }


def build_readme() -> str:
    return f"""# Synthetic dataset - LedgerERP AI (Module 0)

All data is FICTIONAL. Currency PKR. Generated by `scripts/generate_synthetic_data.py`
from `scripts/dataset_definition.py` (single source of truth). Do not edit these files by hand.

| Path | What it is |
|---|---|
| invoices/ | {len(ds.PDF_FIXTURES)} supplier invoice PDFs (3 layouts, incl. edge cases) |
| bank_statements/{ds.MAIN_CSV} | {len(ds.BANK_TXNS)} bank rows (incl. one deliberate duplicate row) |
| bank_statements/{ds.DUPLICATE_CSV} | byte-identical re-upload for S7 |
| ground_truth.json | expected outcome for S1-S13 + edge case EC1 |
| seed_manifest.json | file hashes, fingerprints, record inventory (existing / to seed / never seed) |

Regenerate: `uv run python scripts/generate_synthetic_data.py`
Validate:   `uv run python scripts/validate_synthetic_data.py`

GST is 17% to stay identical to the invoices already created in ERPNext.
"""


def build_catalog() -> str:
    lines = ["# Synthetic Data Catalog - LedgerERP AI", "",
             "Generated from `scripts/dataset_definition.py`. All values PKR, fictional.", "",
             "## Purchase invoices", "",
             "| Key | Supplier | Bill No | Date | Due | Subtotal | GST | Adj | Total | ERPNext ID | Status | Scenarios |",
             "|---|---|---|---|---|---:|---:|---:|---:|---|---|---|"]
    for i in ds.INVOICES + ds.EXTERNAL_INVOICES:
        lines.append(f"| {i.key} | {i.supplier_name} | {i.bill_no} | {i.bill_date} | {i.due_date} | {pkr(i.subtotal)} | "
                     f"{pkr(i.gst)} | {pkr(i.rounding_adjustment)} | {pkr(i.rounded_total)} | {i.erpnext_id or '-'} | "
                     f"{i.record_status} | {', '.join(i.scenarios) or '-'} |")
    lines += ["", "## Payments", "", "| Key | Supplier | Paid | Allocated | Unallocated | Reference | ERPNext ID | Status |",
              "|---|---|---:|---:|---:|---|---|---|"]
    for p in ds.PAYMENTS:
        lines.append(f"| {p.key} | {ds.SUPPLIERS[p.supplier]['name']} | {pkr(p.paid_amount)} | {pkr(p.allocated_amount)} | "
                     f"{pkr(p.unallocated_amount)} | {p.reference_no} | {p.erpnext_id or '-'} | {p.record_status} |")
    lines += ["", "## Bank transactions", "", "| Row | Date | Description | Reference | Debit | Credit | Scenario |",
              "|---|---|---|---|---:|---:|---|"]
    for n, t in enumerate(ds.BANK_TXNS, 1):
        lines.append(f"| {n} | {t.transaction_date} | {t.description} | {t.reference} | "
                     f"{pkr(t.debit) if t.debit else ''} | {pkr(t.credit) if t.credit else ''} | {t.scenario} |")
    lines += ["", "## PDF fixtures", "", "| File | Invoice | Layout | Variant | Scenario |", "|---|---|---|---|---|"]
    for f in ds.PDF_FIXTURES:
        lines.append(f"| {f.filename} | {ds.INV[f.invoice_key].bill_no} | {f.layout} | {f.variant} | {f.scenario} |")
    lines += ["", "## Scenarios", "", "| ID | Name | Classification | Review | Write-back |", "|---|---|---|---|---|"]
    for s in ds.SCENARIOS:
        lines.append(f"| {s['scenario_id']} | {s['scenario_name']} | {s['expected_classification']} | "
                     f"{s['expected_review_required']} | {s['writeback_condition']} |")
    lines += ["", "## The INV-1002 conflict (S2)", "",
              "ERPNext INV-1002 belongs to BluePeak Logistics (ACC-PINV-2026-00002). The bank line "
              "'APEX OFFC SUPPLIES INV 1002' refers to Apex's own invoice series. Supplier invoice numbers "
              "are only unique PER SUPPLIER, so the matcher must resolve the supplier first and then search "
              "bill numbers inside that supplier only. Planned record P1 (Apex, INV-1002, PKR 75,000) is the "
              "correct target; it gets a distinct ERPNext ID only after seeding.", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Safe writing
# ---------------------------------------------------------------------------
def previously_managed(root: Path) -> set[str]:
    m = root / MANIFEST
    if not m.exists():
        return set()
    try:
        data = json.loads(m.read_text(encoding="utf-8"))
        return set(data.get("managed_files", []))
    except (json.JSONDecodeError, OSError):
        return set()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=".", help="project root to write into (default: current dir)")
    ap.add_argument("--force", action="store_true", help="allow replacing files not created by this generator")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.out).resolve()
    say = (lambda *a: None) if args.quiet else print

    errors = validate_definition()
    if errors:
        print("DEFINITION ERRORS - nothing written:", *errors, sep="\n  ")
        return 1

    # 1) build everything in memory first
    files: dict[str, bytes] = {}
    for fx in ds.PDF_FIXTURES:
        rel = f"invoices/{fx.filename}"
        files[rel] = files[f"invoices/{fx.copy_of}"] if fx.variant == "exact_copy" else build_pdf_bytes(fx)
    rows = bank_rows()
    csv_bytes = build_csv_bytes(rows)
    files["bank_statements/" + ds.MAIN_CSV] = csv_bytes
    files["bank_statements/" + ds.DUPLICATE_CSV] = csv_bytes  # byte-identical (S7)
    fps = [txn_fingerprint(r) for r in rows]
    file_hashes = {k: sha256_bytes(v) for k, v in files.items()}

    files["ground_truth.json"] = dump_json(build_ground_truth(rows, fps, file_hashes))
    files["README.md"] = build_readme().encode("utf-8")
    manifest = build_manifest(file_hashes, fps)

    targets = {str(SYN_DIR / k).replace("\\", "/"): v for k, v in files.items()}
    targets[str(CATALOG).replace("\\", "/")] = build_catalog().encode("utf-8")
    manifest["managed_files"] = sorted(targets) + [str(MANIFEST).replace("\\", "/")]
    manifest["generated_file_sha256"] = {k: sha256_bytes(v) for k, v in sorted(targets.items())}
    targets[str(MANIFEST).replace("\\", "/")] = dump_json(manifest)

    # 2) safety check - never silently replace files we do not own
    owned = previously_managed(root)
    conflicts = [rel for rel, data in targets.items()
                 if (root / rel).exists() and rel not in owned and (root / rel).read_bytes() != data]
    if conflicts and not args.force:
        print("REFUSING TO OVERWRITE files not created by this generator:", *conflicts, sep="\n  ")
        print("Move them away or re-run with --force.")
        return 2
    for d in (root / INVOICE_DIR, root / BANK_DIR):
        if d.exists():
            strays = [p.name for p in d.iterdir() if str(p.relative_to(root)).replace("\\", "/") not in targets]
            if strays:
                say(f"NOTE: leaving unrelated files untouched in {d.relative_to(root)}: {strays}")

    # 3) write
    changed = 0
    for rel, data in targets.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists() and p.read_bytes() == data:
            continue
        p.write_bytes(data)
        changed += 1
    say(f"OK - {len(targets)} managed files, {changed} written/updated, {len(targets) - changed} unchanged.")
    say(f"logical_dataset_sha256 = {manifest['logical_dataset_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
