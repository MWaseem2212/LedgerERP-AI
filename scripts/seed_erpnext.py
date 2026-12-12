"""
LedgerERP AI - Module 0: OPTIONAL ERPNext seeding of the PLANNED purchase invoices.

SAFETY RULES
  * Dry-run by default: prints payloads, makes NO network calls, needs NO credentials.
  * --apply is required to talk to ERPNext, and asks you to type YES.
  * Creates Purchase Invoices as DRAFT only. --submit asks for a second YES per invoice.
  * Never creates or submits Payment Entries (those belong to the approval workflow).
  * Never creates Suppliers. Skips anything already present (supplier + bill_no) -> idempotent.
  * Credentials come only from environment variables:
        ERPNEXT_URL, ERPNEXT_API_KEY, ERPNEXT_API_SECRET, ERPNEXT_GST_ACCOUNT
  * Never runs automatically - the generator does not import or call it.

Usage:
    uv run python scripts/seed_erpnext.py                      # dry-run
    uv run python scripts/seed_erpnext.py --only P1 P2         # dry-run for some records
    uv run python scripts/seed_erpnext.py --apply              # create drafts (asks YES)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dataset_definition as ds  # noqa: E402

TIMEOUT = 15
MAX_ATTEMPTS = 3


def build_payload(inv: ds.Invoice, gst_account: str) -> dict:
    return {
        "doctype": "Purchase Invoice",
        "company": ds.COMPANY["name"],
        "supplier": inv.supplier_name,
        "bill_no": inv.bill_no,
        "bill_date": inv.bill_date.isoformat(),
        "posting_date": inv.posting_date.isoformat(),
        "set_posting_time": 1,
        "due_date": inv.due_date.isoformat(),
        "currency": "PKR",
        "items": [{"item_code": i.item_code, "item_name": i.description, "description": i.description,
                   "qty": str(i.qty), "rate": f"{i.rate:.2f}", "uom": i.uom} for i in inv.items],
        "taxes": [{"charge_type": "On Net Total", "account_head": gst_account,
                   "rate": 17, "description": "GST @ 17%"}],
        "remarks": f"LedgerERP AI synthetic fixture {inv.key} (dataset {ds.DATASET_VERSION})",
    }


class Client:
    def __init__(self, url: str, key: str, secret: str):
        import requests  # imported only in --apply mode
        self.base = url.rstrip("/")
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"token {key}:{secret}", "Accept": "application/json"})

    def _get(self, path: str, params=None):
        last = None
        for attempt in range(1, MAX_ATTEMPTS + 1):  # bounded retry - GET is safe to repeat
            try:
                r = self.s.get(f"{self.base}{path}", params=params, timeout=TIMEOUT)
                if r.status_code >= 500:
                    raise RuntimeError(f"HTTP {r.status_code}")
                return r
            except Exception as e:  # noqa: BLE001
                last = e
                time.sleep(2 ** (attempt - 1))
        raise RuntimeError(f"GET {path} failed after {MAX_ATTEMPTS} attempts: {last}")

    def exists(self, doctype: str, name: str) -> bool:
        return self._get(f"/api/resource/{doctype}/{name}").status_code == 200

    def find_invoice(self, supplier: str, bill_no: str) -> list[dict]:
        r = self._get("/api/resource/Purchase Invoice", params={
            "filters": json.dumps([["supplier", "=", supplier], ["bill_no", "=", bill_no], ["docstatus", "!=", 2]]),
            "fields": json.dumps(["name", "docstatus", "rounded_total", "grand_total"])})
        r.raise_for_status()
        return r.json().get("data", [])

    def create(self, payload: dict) -> dict:
        # POST is NOT blindly retried: on any error we re-check with find_invoice first (idempotency).
        r = self.s.post(f"{self.base}/api/resource/Purchase Invoice", json=payload, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()["data"]

    def submit(self, name: str) -> dict:
        r = self.s.put(f"{self.base}/api/resource/Purchase Invoice/{name}", json={"docstatus": 1}, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()["data"]


def confirm(prompt: str) -> bool:
    return input(f"{prompt}\nType YES to continue: ").strip() == "YES"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="really call ERPNext (default is dry-run)")
    ap.add_argument("--submit", action="store_true", help="also submit each created draft (asks per invoice)")
    ap.add_argument("--only", nargs="*", help="limit to these record keys, e.g. P1 P6")
    args = ap.parse_args(argv)

    targets = [i for i in ds.INVOICES if i.record_status == ds.PLANNED_SEED]
    if args.only:
        targets = [i for i in targets if i.key in set(args.only)]
    gst_account = os.environ.get("ERPNEXT_GST_ACCOUNT", "<set ERPNEXT_GST_ACCOUNT>")

    print(f"Planned Purchase Invoices to seed: {len(targets)} (Payment Entries: never)")
    if not args.apply:
        for inv in targets:
            print(f"\n--- DRY RUN {inv.key}: {inv.supplier_name} {inv.bill_no} expected total PKR {inv.rounded_total:,.2f}")
            print(json.dumps(build_payload(inv, gst_account), indent=2))
        print("\nDRY RUN ONLY - nothing was sent. Re-run with --apply to create drafts.")
        return 0

    env = {k: os.environ.get(k) for k in ("ERPNEXT_URL", "ERPNEXT_API_KEY", "ERPNEXT_API_SECRET", "ERPNEXT_GST_ACCOUNT")}
    missing = [k for k, v in env.items() if not v]
    if missing:
        print("Missing environment variables:", ", ".join(missing))
        return 2
    if not confirm(f"About to create up to {len(targets)} DRAFT Purchase Invoices in {env['ERPNEXT_URL']}."):
        print("Cancelled.")
        return 0

    c = Client(env["ERPNEXT_URL"], env["ERPNEXT_API_KEY"], env["ERPNEXT_API_SECRET"])
    report = []
    for inv in targets:
        tag = f"{inv.key} {inv.supplier_name} {inv.bill_no}"
        if not c.exists("Supplier", inv.supplier_name):
            report.append((tag, "SKIPPED - supplier not in ERPNext (never auto-created)")); continue
        missing_items = [i.item_code for i in inv.items if not c.exists("Item", i.item_code)]
        if missing_items:
            report.append((tag, f"SKIPPED - create these Items in ERPNext first: {missing_items}")); continue
        found = c.find_invoice(inv.supplier_name, inv.bill_no)
        if found:
            report.append((tag, f"ALREADY EXISTS as {found[0]['name']} - not touched")); continue
        try:
            doc = c.create(build_payload(inv, env["ERPNEXT_GST_ACCOUNT"]))
        except Exception as e:  # noqa: BLE001
            again = c.find_invoice(inv.supplier_name, inv.bill_no)  # did it land anyway?
            report.append((tag, f"CREATE ERROR {e}; present after re-check: {[d['name'] for d in again]}")); continue
        total_ok = f"{float(doc.get('rounded_total') or doc.get('grand_total')):.2f}" == f"{inv.rounded_total:.2f}"
        note = "" if total_ok else f"  !! ERPNext total {doc.get('rounded_total')} != expected {inv.rounded_total}"
        report.append((tag, f"CREATED DRAFT {doc['name']}{note}"))
        if args.submit and total_ok and confirm(f"Submit {doc['name']} ({tag})?"):
            c.submit(doc["name"])
            report.append((tag, f"SUBMITTED {doc['name']}"))

    print("\nSeed report:")
    for tag, msg in report:
        print(f"  {tag}: {msg}")
    print("\nNext: copy each new ERPNext ID into dataset_definition.py (erpnext_id + record_status=EXISTING), "
          "then re-run the generator and validator.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
