"""
LedgerERP AI - Module 0: validation of the synthetic dataset.

Usage (from project root):
    uv run python scripts/validate_synthetic_data.py

Exit code 0 = all checks passed. Read-only: never modifies data/ and never calls ERPNext.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dataset_definition as ds  # noqa: E402

ROOT = Path(".").resolve()
SYN = ROOT / "data" / "synthetic"
D = Decimal

# Frozen, independent copy of the records that already exist in ERPNext.
# Deliberately NOT imported from dataset_definition: if someone edits the
# definition by mistake, this check catches it.
FROZEN_EXISTING_INVOICES = {
    "ACC-PINV-2026-00001": dict(supplier="Apex Office Supplies", bill_no="INV-1001", posting="2026-12-01",
                                due="2026-12-15", subtotal=D("128205.13"), gst=D("21794.87"), adj=D("0.00"),
                                total=D("150000.00"), outstanding=D("150000.00"), status="Unpaid"),
    "ACC-PINV-2026-00002": dict(supplier="BluePeak Logistics", bill_no="INV-1002", posting="2026-12-02",
                                due="2026-12-17", subtotal=D("85470.08"), gst=D("14529.91"), adj=D("0.01"),
                                total=D("100000.00"), outstanding=D("60000.00"), status="Partly Paid"),
    "ACC-PINV-2026-00003": dict(supplier="Cedar Industrial Parts", bill_no="INV-1003", posting="2026-12-03",
                                due="2026-12-18", subtotal=D("42735.04"), gst=D("7264.96"), adj=D("0.00"),
                                total=D("50000.00"), outstanding=D("0.00"), status="Paid"),
}
FROZEN_EXISTING_PAYMENTS = {
    "ACC-PAY-2026-00001": dict(supplier="BluePeak Logistics", paid=D("40000.00"), allocated=D("40000.00"),
                               unallocated=D("0.00"), ref="BP-INV1002-PARTIAL-01", invoice="ACC-PINV-2026-00002"),
    "ACC-PAY-2026-00002": dict(supplier="Cedar Industrial Parts", paid=D("55000.00"), allocated=D("50000.00"),
                               unallocated=D("5000.00"), ref="CED-INV1003-OVERPAY-01", invoice="ACC-PINV-2026-00003"),
}
GT_FIELDS = ["scenario_id", "scenario_name", "invoice_number", "supplier", "bank_transaction_reference",
             "expected_amount", "expected_allocated_amount", "expected_unallocated_amount",
             "expected_outstanding_amount", "expected_classification", "expected_match_type",
             "expected_review_required", "expected_writeback_allowed", "explanation"]

results: list[tuple[str, bool, str]] = []


def check(name):
    def deco(fn):
        def run():
            try:
                msg = fn() or ""
                results.append((name, True, msg))
            except AssertionError as e:
                results.append((name, False, str(e)))
            except Exception as e:  # noqa: BLE001
                results.append((name, False, f"{type(e).__name__}: {e}"))
        run.__name__ = fn.__name__
        CHECKS.append(run)
        return run
    return deco


CHECKS = []


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def pdf_text(p: Path) -> str:
    with pymupdf.open(p) as doc:
        return "\n".join(page.get_text() for page in doc)


def load_csv(name):
    with open(SYN / "bank_statements" / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pkr(x):
    return f"{x:,.2f}"


# ---------------------------------------------------------------------------
@check("1. All PDFs exist and contain extractable text")
def c1():
    assert 8 <= len(ds.PDF_FIXTURES) <= 10, "need 8-10 PDFs"
    for fx in ds.PDF_FIXTURES:
        p = SYN / "invoices" / fx.filename
        assert p.exists(), f"missing {fx.filename}"
        t = pdf_text(p)
        assert len(t.strip()) > 200, f"too little text in {fx.filename}"
        inv = ds.INV[fx.invoice_key]
        assert inv.bill_no in t, f"{fx.filename}: bill no not extractable"
        assert "PKR" in t, f"{fx.filename}: currency PKR missing"
    return f"{len(ds.PDF_FIXTURES)} PDFs readable with PyMuPDF"


@check("2. Bank CSV has 15-20 rows, correct columns, balances continuous")
def c2():
    rows = load_csv(ds.MAIN_CSV)
    assert 15 <= len(rows) <= 20, f"{len(rows)} rows"
    assert tuple(rows[0].keys()) == ds.CSV_COLUMNS, "column mismatch"
    bal = ds.BANK["opening_balance"]
    prev_row = None
    for r in rows:
        dr = D(r["debit"] or "0"); cr = D(r["credit"] or "0")
        assert (dr == 0) != (cr == 0), f"row must be debit XOR credit: {r}"
        if prev_row and {k: r[k] for k in r} == prev_row:
            continue  # deliberate exported duplicate (S7) - balance does not move
        bal = bal - dr + cr
        assert D(r["balance"]) == bal, f"balance break at {r['reference']}"
        prev_row = dict(r)
    return f"{len(rows)} rows, closing balance {pkr(bal)}"


@check("3. Invoice totals reconcile (definition AND PDFs)")
def c3():
    for inv in ds.INVOICES + ds.EXTERNAL_INVOICES:
        assert inv.subtotal + inv.gst + inv.rounding_adjustment == inv.rounded_total, inv.key
        assert inv.rounded_total == inv.stated_total, inv.key
    for fx in ds.PDF_FIXTURES:
        t = pdf_text(SYN / "invoices" / fx.filename)
        inv = ds.INV[fx.invoice_key]
        if fx.variant == "missing_total":
            assert "Grand Total" not in t and pkr(inv.rounded_total) not in t, "EC1 PDF must not show a total"
        elif fx.variant == "amount_discrepancy":
            assert pkr(inv.rounded_total) not in t, "S8 PDF must NOT show the ERPNext total"
            assert "64,350.00" in t, "S8 PDF total should be 64,350.00"
        else:
            assert pkr(inv.subtotal) in t and pkr(inv.gst) in t and pkr(inv.rounded_total) in t, fx.filename
    return "subtotal + GST + adjustment = total for all invoices; PDFs agree except deliberate cases"


@check("4. Payment allocations and outstanding balances are correct")
def c4():
    for p in ds.PAYMENTS:
        assert p.allocated_amount + p.unallocated_amount == p.paid_amount, p.key
        assert p.allocated_amount <= p.paid_amount, p.key
        for inv_key, amt in p.allocations:
            assert amt <= ds.INV[inv_key].rounded_total, f"{p.key} over-allocates {inv_key}"
            assert ds.INV[inv_key].supplier == p.supplier, f"{p.key} supplier mismatch"
    return f"{len(ds.PAYMENTS)} payments OK"


@check("5. Existing ERPNext records preserved exactly")
def c5():
    by_id = {i.erpnext_id: i for i in ds.INVOICES if i.erpnext_id}
    assert set(FROZEN_EXISTING_INVOICES) <= set(by_id), "an existing ERPNext invoice is missing or its ID changed"
    for eid, f in FROZEN_EXISTING_INVOICES.items():
        i = by_id[eid]
        got = dict(supplier=i.supplier_name, bill_no=i.bill_no, posting=i.posting_date.isoformat(),
                   due=i.due_date.isoformat(), subtotal=i.subtotal, gst=i.gst, adj=i.rounding_adjustment,
                   total=i.rounded_total, outstanding=i.stated_outstanding, status=i.erpnext_status)
        assert got == f, f"{eid} differs: {got}"
    pay = {p.erpnext_id: p for p in ds.PAYMENTS if p.erpnext_id}
    assert set(FROZEN_EXISTING_PAYMENTS) <= set(pay), "an existing ERPNext payment is missing or its ID changed"
    for eid, f in FROZEN_EXISTING_PAYMENTS.items():
        p = pay[eid]
        got = dict(supplier=ds.SUPPLIERS[p.supplier]["name"], paid=p.paid_amount, allocated=p.allocated_amount,
                   unallocated=p.unallocated_amount, ref=p.reference_no, invoice=ds.INV[p.allocations[0][0]].erpnext_id)
        assert got == f, f"{eid} differs: {got}"
    return "3 invoices + 2 payments match the frozen ERPNext snapshot"


@check("6. Ground truth covers S1-S13 with all required fields, consistent with CSV")
def c6():
    gt = json.loads((SYN / "ground_truth.json").read_text(encoding="utf-8"))
    ids = [s["scenario_id"] for s in gt["scenarios"]]
    assert ids == [f"S{i}" for i in range(1, 14)], ids
    rows = load_csv(ds.MAIN_CSV)
    for s in gt["scenarios"]:
        missing = [f for f in GT_FIELDS if f not in s]
        assert not missing, f"{s['scenario_id']} missing {missing}"
        for k in ("expected_amount", "expected_allocated_amount", "expected_unallocated_amount"):
            assert re.fullmatch(r"\d+\.\d{2}", s[k]), f"{s['scenario_id']}.{k} not a 2-dp string"
        if s["bank_csv_row"]:
            r = rows[s["bank_csv_row"] - 1]
            assert r["reference"] == s["bank_transaction_reference"], s["scenario_id"]
            assert D(r["debit"] or r["credit"]) == D(s["expected_amount"]), s["scenario_id"]
    s2 = gt["scenarios"][1]
    assert s2["supplier"] == "Apex Office Supplies" and s2["erpnext_invoice_id"] is None, "S2 must target planned Apex invoice"
    return "13 scenarios, amounts tie to CSV rows"


@check("7. Duplicate cases deliberately represented")
def c7():
    inv = SYN / "invoices"
    assert sha(inv / "05_nova_NP-5521.pdf") == sha(inv / "06_nova_NP-5521_reupload.pdf"), "S6 PDFs differ"
    bs = SYN / "bank_statements"
    assert sha(bs / ds.MAIN_CSV) == sha(bs / ds.DUPLICATE_CSV), "S7 CSV files differ"
    m = json.loads((SYN / "seed_manifest.json").read_text(encoding="utf-8"))
    fps = m["bank_statement"]["transaction_fingerprints"]
    dups = {f for f in fps if fps.count(f) > 1}
    assert len(dups) == 1, f"expected exactly one duplicated fingerprint, got {len(dups)}"
    return "S6 same PDF hash, S7 same CSV hash + 1 repeated row fingerprint"


@check("8. Re-running the generator gives the same dataset (byte-identical)")
def c8():
    m = json.loads((SYN / "seed_manifest.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([sys.executable, str(Path(__file__).parent / "generate_synthetic_data.py"),
                            "--out", tmp, "--quiet"], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        m2 = json.loads((Path(tmp) / "data/synthetic/seed_manifest.json").read_text(encoding="utf-8"))
    assert m["logical_dataset_sha256"] == m2["logical_dataset_sha256"], "logical hash changed"
    assert m["generated_file_sha256"] == m2["generated_file_sha256"], "file bytes changed"
    for rel, h in m["generated_file_sha256"].items():
        assert sha(ROOT / rel) == h, f"{rel} on disk differs from manifest (edited by hand?)"
    return f"logical hash {m['logical_dataset_sha256'][:16]}... stable"


SECRET_PATTERNS = {
    "api key/secret literal": re.compile(r"(?i)(api[_-]?(key|secret)|token|password)\s*[:=]\s*['\"][A-Za-z0-9]{12,}['\"]"),
    "frappe token header": re.compile(r"(?i)token\s+[a-f0-9]{10,}:[a-f0-9]{10,}"),
    "CNIC": re.compile(r"\b\d{5}-\d{7}-\d\b"),
    "IBAN": re.compile(r"\bPK\d{2}[A-Z]{4}\d{16}\b"),
    "mobile number": re.compile(r"\b03\d{2}-?\d{7}\b"),
}
EMAIL = re.compile(r"[\w.+-]+@([\w-]+\.)+[\w-]+")


@check("9. No real confidential information or credentials")
def c9():
    texts = {}
    for p in list((ROOT / "scripts").glob("*.py")) + list(SYN.rglob("*.json")) + list(SYN.rglob("*.csv")) \
            + list(SYN.rglob("*.md")) + [ROOT / "docs/synthetic-data-catalog.md"]:
        if p.exists():
            texts[str(p.relative_to(ROOT))] = p.read_text(encoding="utf-8")
    for p in (SYN / "invoices").glob("*.pdf"):
        texts[str(p.relative_to(ROOT))] = pdf_text(p)
    hits = []
    for name, t in texts.items():
        for label, rx in SECRET_PATTERNS.items():
            if rx.search(t):
                hits.append(f"{name}: {label}")
        for e in EMAIL.finditer(t):
            if not e.group(0).endswith(".example"):
                hits.append(f"{name}: non-fictional email {e.group(0)}")
    assert not hits, "; ".join(hits)
    return f"scanned {len(texts)} files"


def main() -> int:
    if not SYN.exists():
        print("data/synthetic not found - run the generator first.")
        return 1
    for c in CHECKS:
        c()
    width = max(len(n) for n, _, _ in results)
    for name, ok, msg in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {name.ljust(width)}  {msg}")
    failed = sum(1 for _, ok, _ in results if not ok)
    print(f"\n{len(results) - failed}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
