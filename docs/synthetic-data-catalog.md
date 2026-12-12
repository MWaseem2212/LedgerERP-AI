# Synthetic Data Catalog - LedgerERP AI

Generated from `scripts/dataset_definition.py`. All values PKR, fictional.

## Purchase invoices

| Key | Supplier | Bill No | Date | Due | Subtotal | GST | Adj | Total | ERPNext ID | Status | Scenarios |
|---|---|---|---|---|---:|---:|---:|---:|---|---|---|
| E1 | Apex Office Supplies | INV-1001 | 2026-12-01 | 2026-12-15 | 128,205.13 | 21,794.87 | 0.00 | 150,000.00 | ACC-PINV-2026-00001 | EXISTING_IN_ERPNEXT | S1, S7 |
| E2 | BluePeak Logistics | INV-1002 | 2026-12-02 | 2026-12-17 | 85,470.08 | 14,529.91 | 0.01 | 100,000.00 | ACC-PINV-2026-00002 | EXISTING_IN_ERPNEXT | S3 |
| E3 | Cedar Industrial Parts | INV-1003 | 2026-12-03 | 2026-12-18 | 42,735.04 | 7,264.96 | 0.00 | 50,000.00 | ACC-PINV-2026-00003 | EXISTING_IN_ERPNEXT | S4 |
| P1 | Apex Office Supplies | INV-1002 | 2026-12-04 | 2026-12-19 | 64,102.56 | 10,897.44 | 0.00 | 75,000.00 | - | PLANNED_NEEDS_ERPNEXT_SEEDING | S2 |
| P2 | Summit IT Services | SIT-2026-0411 | 2026-12-04 | 2026-12-19 | 21,367.52 | 3,632.48 | 0.00 | 25,000.00 | - | PLANNED_NEEDS_ERPNEXT_SEEDING | S13 |
| P3 | Summit IT Services | SIT-2026-0412 | 2026-12-05 | 2026-12-20 | 21,367.52 | 3,632.48 | 0.00 | 25,000.00 | - | PLANNED_NEEDS_ERPNEXT_SEEDING | S13 |
| P4 | Nova Packaging | NP-5521 | 2026-12-03 | 2026-12-18 | 40,000.00 | 6,800.00 | 0.00 | 46,800.00 | - | PLANNED_NEEDS_ERPNEXT_SEEDING | S6 |
| P5 | Nova Packaging | NP-5530 | 2026-12-06 | 2026-12-21 | 50,000.00 | 8,500.00 | 0.00 | 58,500.00 | - | PLANNED_NEEDS_ERPNEXT_SEEDING | S8 |
| P6 | Cedar Industrial Parts | CIP-7781 | 2026-12-04 | 2026-12-19 | 30,000.00 | 5,100.00 | 0.00 | 35,100.00 | - | PLANNED_NEEDS_ERPNEXT_SEEDING | S11 |
| P7 | BluePeak Logistics | BPL-3340 | 2026-12-05 | 2026-12-20 | 20,000.00 | 3,400.00 | 0.00 | 23,400.00 | - | PLANNED_NEEDS_ERPNEXT_SEEDING | S10 |
| P8 | Summit IT Services | SIT-2026-0398 | 2026-12-02 | 2026-12-17 | 70,000.00 | 11,900.00 | 0.00 | 81,900.00 | - | PLANNED_NEEDS_ERPNEXT_SEEDING | S12 |
| P9 | Apex Office Supplies | INV-1004 | 2026-12-08 | 2026-12-23 | 25,000.00 | 4,250.00 | 0.00 | 29,250.00 | - | PLANNED_NEEDS_ERPNEXT_SEEDING | - |
| P10 | BluePeak Logistics | BPL-3355 | 2026-12-07 | 2026-12-22 | 10,000.00 | 1,700.00 | 0.00 | 11,700.00 | - | PLANNED_NEEDS_ERPNEXT_SEEDING | EC1 |
| X1 | Zarghun Chemical Works | ZCW-0091 | 2026-12-05 | 2026-12-20 | 35,000.00 | 5,950.00 | 0.00 | 40,950.00 | - | NOT_IN_ERPNEXT_NEVER_SEED | S9 |

## Payments

| Key | Supplier | Paid | Allocated | Unallocated | Reference | ERPNext ID | Status |
|---|---|---:|---:|---:|---|---|---|
| EP1 | BluePeak Logistics | 40,000.00 | 40,000.00 | 0.00 | BP-INV1002-PARTIAL-01 | ACC-PAY-2026-00001 | EXISTING_IN_ERPNEXT |
| EP2 | Cedar Industrial Parts | 55,000.00 | 50,000.00 | 5,000.00 | CED-INV1003-OVERPAY-01 | ACC-PAY-2026-00002 | EXISTING_IN_ERPNEXT |
| PP3 | Apex Office Supplies | 150,000.00 | 150,000.00 | 0.00 | INV-1001 | - | PLANNED_TEST_SPEC_DO_NOT_SEED |
| PP4 | Cedar Industrial Parts | 35,100.00 | 35,100.00 | 0.00 | CIP-7781 | - | PLANNED_TEST_SPEC_DO_NOT_SEED |
| PP5 | Summit IT Services | 81,900.00 | 81,900.00 | 0.00 | SIT-2026-0398 | - | PLANNED_TEST_SPEC_DO_NOT_SEED |

## Bank transactions

| Row | Date | Description | Reference | Debit | Credit | Scenario |
|---|---|---|---|---:|---:|---|
| 1 | 2026-12-01 | IBFT INWARD MEHRAN ENTERPRISES CUST RCPT | CR-881201 |  | 850,000.00 | NOISE |
| 2 | 2026-12-02 | BANK CHARGES SMS ALERT & SERVICE FEE NOV | BC-NOV26 | 4,500.00 |  | NOISE |
| 3 | 2026-12-03 | PAYROLL TRANSFER STAFF SALARIES NOV | PAY-NOV26 | 320,000.00 |  | NOISE |
| 4 | 2026-12-05 | IBFT OUTWARD BLUEPEAK LOGISTICS PARTIAL PMT | BP-INV1002-PARTIAL-01 | 40,000.00 |  | S3 |
| 5 | 2026-12-06 | IBFT OUTWARD CEDAR INDUSTRIAL PARTS | CED-INV1003-OVERPAY-01 | 55,000.00 |  | S4 |
| 6 | 2026-12-07 | FUNDS TRANSFER APEX OFFICE SUPPLIES INV-1001 | INV-1001 | 150,000.00 |  | S1 |
| 7 | 2026-12-07 | FUNDS TRANSFER APEX OFFICE SUPPLIES INV-1001 | INV-1001 | 150,000.00 |  | S7 |
| 8 | 2026-12-07 | CASH DEPOSIT BR 0457 DEPOSITOR NOT IDENTIFIED | CD-0457 |  | 20,000.00 | S5 |
| 9 | 2026-12-08 | APEX OFFC SUPPLIES INV 1002 | IBFT-778812 | 75,000.00 |  | S2 |
| 10 | 2026-12-08 | Summit payment | IBFT-778930 | 25,000.00 |  | S13 |
| 11 | 2026-12-08 | IBFT OUTWARD CEDAR IND PARTS CIP-7781 | CIP-7781 | 35,100.00 |  | S11 |
| 12 | 2026-12-09 | IBFT OUTWARD BLUEPEAK LOGISTICS BPL-3340 | BPL-3340 | 23,400.00 |  | S10 |
| 13 | 2026-12-09 | IBFT OUTWARD SUMMIT IT SERVICES SIT-2026-0398 | SIT-2026-0398 | 81,900.00 |  | S12 |
| 14 | 2026-12-09 | UTILITY BILL PAYMENT ELECTRICITY DEC | UB-77120 | 18,650.00 |  | NOISE |
| 15 | 2026-12-10 | ATM CASH WITHDRAWAL PETTY CASH | ATM-55102 | 2,000.00 |  | NOISE |
| 16 | 2026-12-10 | IBFT INWARD QADRI AND SONS CUST RCPT | CR-881210 |  | 120,000.00 | NOISE |
| 17 | 2026-12-10 | SALES TAX CHALLAN PAYMENT DEC | PSID-DEC26 | 9,500.00 |  | NOISE |

## PDF fixtures

| File | Invoice | Layout | Variant | Scenario |
|---|---|---|---|---|
| 01_apex_INV-1001.pdf | INV-1001 | classic | normal | S1 |
| 02_bluepeak_INV-1002.pdf | INV-1002 | band | normal | S3 |
| 03_cedar_INV-1003.pdf | INV-1003 | compact | normal | S4 |
| 04_apex_INV-1002_spelling_variant.pdf | INV-1002 | band | supplier_spelling | S2 |
| 05_nova_NP-5521.pdf | NP-5521 | classic | normal | S6 |
| 06_nova_NP-5521_reupload.pdf | NP-5521 | classic | exact_copy | S6 |
| 07_nova_NP-5530_amount_discrepancy.pdf | NP-5530 | classic | amount_discrepancy | S8 |
| 08_zarghun_ZCW-0091_unknown_supplier.pdf | ZCW-0091 | compact | normal | S9 |
| 09_cedar_CIP-7781.pdf | CIP-7781 | compact | normal | S11 |
| 10_bluepeak_BPL-3355_missing_total.pdf | BPL-3355 | band | missing_total | EC1 |

## Scenarios

| ID | Name | Classification | Review | Write-back |
|---|---|---|---|---|
| S1 | Exact Match | EXACT_MATCH | True | AFTER_HUMAN_APPROVAL |
| S2 | Supplier Description Variation | FUZZY_MATCH | True | AFTER_P1_IS_SEEDED_AND_HUMAN_APPROVAL |
| S3 | Partial Payment | UNDERPAYMENT | True | ALREADY_RECORDED_AS_ACC-PAY-2026-00001 |
| S4 | Overpayment | OVERPAYMENT | True | ALREADY_RECORDED_AS_ACC-PAY-2026-00002 |
| S5 | Unmatched Transaction | UNMATCHED_PAYMENT | True | NEVER |
| S6 | Duplicate Supplier Invoice | DUPLICATE_INVOICE | True | NEVER |
| S7 | Duplicate Bank Transaction | DUPLICATE_TRANSACTION | True | NEVER |
| S8 | Invoice Amount Discrepancy | AMOUNT_DISCREPANCY | True | NEVER |
| S9 | Unknown Supplier | UNKNOWN_SUPPLIER | True | NEVER_CREATE_SUPPLIER_AUTOMATICALLY |
| S10 | Rejected Approval | EXACT_MATCH | True | APPROVER_REJECTED |
| S11 | Successful Approved Write-back | EXACT_MATCH | True | APPROVED_BY_AUTHORIZED_HUMAN |
| S12 | ERPNext API Failure | EXACT_MATCH | True | APPROVED_BUT_API_UNAVAILABLE |
| S13 | Ambiguous Payment | AMBIGUOUS_MATCH | True | BLOCKED_UNTIL_HUMAN_PICKS_INVOICE |

## The INV-1002 conflict (S2)

ERPNext INV-1002 belongs to BluePeak Logistics (ACC-PINV-2026-00002). The bank line 'APEX OFFC SUPPLIES INV 1002' refers to Apex's own invoice series. Supplier invoice numbers are only unique PER SUPPLIER, so the matcher must resolve the supplier first and then search bill numbers inside that supplier only. Planned record P1 (Apex, INV-1002, PKR 75,000) is the correct target; it gets a distinct ERPNext ID only after seeding.
