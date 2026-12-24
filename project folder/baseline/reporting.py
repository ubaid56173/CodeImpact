from billing import create_invoice, summarize_invoice
from models import Customer, customer_label


def build_report(customers: list[Customer], sku: str, quantity: int) -> list[str]:
    rows = [customer_label(customer) for customer in customers if customer.active]
    rows.append(f"invoice={create_invoice(sku, quantity):.2f}")
    rows.append(summarize_invoice(sku, quantity))
    return rows
