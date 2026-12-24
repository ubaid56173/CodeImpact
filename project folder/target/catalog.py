from models import Customer


def lookup_price(sku: str, region: str) -> float:
    prices = {"A100": 10.0, "B200": 25.0, "C300": 40.0}
    return prices.get(sku, 0.0)


def find_customer(customers: list[Customer], customer_id: int) -> Customer | None:
    for customer in customers:
        if customer.customer_id == customer_id:
            return customer
    return None
