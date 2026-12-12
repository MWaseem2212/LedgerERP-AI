from datetime import date
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException

from ledgererp_ai.services.invoice_ai_extraction_service import (
    invoice_ai_extraction_service,
)


MONEY_TOLERANCE = Decimal("0.02")


class InvoiceValidationService:
    """Validate extracted invoice data and financial calculations."""

    def validate(
    self,
    file_hash: str,
    extraction_result: dict | None = None,
) -> dict:
        # Reuse the actual Groq extraction pipeline.
        result = extraction_result or invoice_ai_extraction_service.extract(file_hash)
        invoice = result["extraction"]

        errors = []
        warnings = []
        checks = []

        def add_check(
            name: str,
            passed: bool,
            message: str,
            expected=None,
            actual=None,
        ):
            checks.append({
                "check_name": name,
                "passed": passed,
                "expected": str(expected) if expected is not None else None,
                "actual": str(actual) if actual is not None else None,
                "message": message,
            })

            if not passed:
                errors.append(message)

        def to_decimal(value):
            if value is None:
                return None

            try:
                number = Decimal(str(value))

                if not number.is_finite():
                    return None

                return number

            except (InvalidOperation, ValueError, TypeError):
                return None

        # 1. Required information checks.
        required_fields = {
            "supplier_name": invoice.get("supplier_name"),
            "invoice_number": invoice.get("invoice_number"),
            "invoice_date": invoice.get("invoice_date"),
            "currency": invoice.get("currency"),
            "subtotal": invoice.get("subtotal"),
            "grand_total": invoice.get("grand_total"),
        }

        for field_name, value in required_fields.items():
            if value is None or value == "":
                warnings.append(
                    f"Required field is missing: {field_name}"
                )

        # 2. Date validation.
        invoice_date = None
        due_date = None

        for field_name in ("invoice_date", "due_date"):
            value = invoice.get(field_name)

            if value is None:
                continue

            try:
                parsed_date = date.fromisoformat(value)

                if field_name == "invoice_date":
                    invoice_date = parsed_date
                else:
                    due_date = parsed_date

                add_check(
                    f"{field_name}_format",
                    True,
                    f"{field_name} has a valid date format.",
                    "YYYY-MM-DD",
                    value,
                )

            except (ValueError, TypeError):
                add_check(
                    f"{field_name}_format",
                    False,
                    f"{field_name} is not a valid YYYY-MM-DD date.",
                    "YYYY-MM-DD",
                    value,
                )

        if invoice_date and due_date:
            passed = due_date >= invoice_date

            add_check(
                "due_date_order",
                passed,
                (
                    "Due date is on or after invoice date."
                    if passed
                    else "Due date cannot be before invoice date."
                ),
                f">= {invoice_date}",
                due_date,
            )

        # 3. Line item validation.
        line_items = invoice.get("line_items") or []
        calculated_line_totals = []

        if not line_items:
            warnings.append("No invoice line items were extracted.")

        for index, item in enumerate(line_items, start=1):
            quantity = to_decimal(item.get("quantity"))
            unit_price = to_decimal(item.get("unit_price"))
            line_total = to_decimal(item.get("line_total"))

            if quantity is None or unit_price is None or line_total is None:
                warnings.append(
                    f"Line item {index}: missing or invalid financial values."
                )
                continue

            if quantity < 0 or unit_price < 0 or line_total < 0:
                add_check(
                    f"line_item_{index}_non_negative",
                    False,
                    f"Line item {index} contains a negative value.",
                )
                continue

            add_check(
                f"line_item_{index}_non_negative",
                True,
                f"Line item {index} values are non-negative.",
            )

            expected_total = quantity * unit_price
            passed = abs(expected_total - line_total) <= MONEY_TOLERANCE

            add_check(
                f"line_item_{index}_total",
                passed,
                (
                    f"Line item {index} total matches quantity × unit price."
                    if passed
                    else f"Line item {index} total does not match quantity × unit price."
                ),
                expected_total,
                line_total,
            )

            calculated_line_totals.append(line_total)

        # 4. Subtotal validation.
        subtotal = to_decimal(invoice.get("subtotal"))

        if subtotal is not None and calculated_line_totals:
            calculated_subtotal = sum(
                calculated_line_totals,
                Decimal("0"),
            )

            passed = (
                abs(calculated_subtotal - subtotal)
                <= MONEY_TOLERANCE
            )

            add_check(
                "subtotal",
                passed,
                (
                    "Subtotal matches the sum of extracted line items."
                    if passed
                    else "Subtotal does not match the sum of extracted line items."
                ),
                calculated_subtotal,
                subtotal,
            )

        elif subtotal is None:
            warnings.append("Subtotal is missing or invalid.")

        # 5. GST validation.
        tax_rate = to_decimal(invoice.get("tax_rate_percent"))
        tax_amount = to_decimal(invoice.get("tax_amount"))

        if subtotal is not None and tax_rate is not None and tax_amount is not None:
            if tax_rate < 0 or tax_amount < 0:
                add_check(
                    "tax_calculation",
                    False,
                    "Tax rate or tax amount cannot be negative.",
                )
            else:
                expected_tax = (
                    subtotal * tax_rate / Decimal("100")
                ).quantize(Decimal("0.01"))

                passed = abs(expected_tax - tax_amount) <= MONEY_TOLERANCE

                add_check(
                    "tax_calculation",
                    passed,
                    (
                        "GST amount matches the extracted tax rate."
                        if passed
                        else "GST amount does not match subtotal × tax rate."
                    ),
                    expected_tax,
                    tax_amount,
                )
        else:
            warnings.append(
                "GST calculation could not be verified because tax information is incomplete."
            )

        # 6. Grand total validation.
        grand_total = to_decimal(invoice.get("grand_total"))

        if subtotal is not None and tax_amount is not None and grand_total is not None:
            expected_grand_total = subtotal + tax_amount

            passed = (
                abs(expected_grand_total - grand_total)
                <= MONEY_TOLERANCE
            )

            add_check(
                "grand_total",
                passed,
                (
                    "Grand total matches subtotal + tax."
                    if passed
                    else "Grand total does not match subtotal + tax."
                ),
                expected_grand_total,
                grand_total,
            )
        else:
            warnings.append(
                "Grand total could not be verified because financial information is incomplete."
            )

        # 7. Final status.
        is_valid = len(errors) == 0

        if errors:
            validation_status = "invalid"
        elif warnings:
            validation_status = "needs_review"
        else:
            validation_status = "valid"

        return {
            "file_hash": result["file_hash"],
            "supplier_name": invoice.get("supplier_name"),
            "invoice_number": invoice.get("invoice_number"),
            "validation_status": validation_status,
            "is_valid": is_valid,
            "errors": errors,
            "warnings": warnings,
            "checks": checks,
        }


invoice_validation_service = InvoiceValidationService()
