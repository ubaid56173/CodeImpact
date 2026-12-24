from catalog import lookup_price


def calculate_total(sku: str, quantity: int) -> float:
    return lookup_price(sku) * quantity


def create_invoice(sku: str, quantity: int) -> float:
    return calculate_total(sku, quantity)


def summarize_invoice(sku: str, quantity: int) -> str:
    total = calculate_total(sku, quantity)
    return f"{sku}: {total:.2f}"
