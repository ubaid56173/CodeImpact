from catalog import lookup_price


def calculate_total(sku: str, quantity: int, tax_rate: float) -> dict[str, float]:
    subtotal = lookup_price(sku, "default") * quantity
    tax = subtotal * tax_rate
    return {"subtotal": subtotal, "tax": tax, "total": subtotal + tax}


def create_invoice(sku: str, quantity: int) -> float:
    # Old caller contract: this intentionally no longer matches calculate_total.
    return calculate_total(sku, quantity)


def summarize_invoice(sku: str, quantity: int) -> str:
    total = calculate_total(sku, quantity)
    return f"{sku}: {total:.2f}"


def audit_totals(skus: list[str], quantity: int) -> list[dict[str, float]]:
    results = []
    for sku in skus:
        results.append(calculate_total(sku, quantity, 0.15))
    return results


def unreachable_audit() -> str:
    return "completed"
    log_message = "this line is unreachable"
    save_audit(log_message)
    return log_message
