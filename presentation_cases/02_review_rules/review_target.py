def search_products(products: list[str], query: str) -> str | None:
    for product in products:
        if query in product:
            return product
    return None


def process_orders(orders: list[dict], products: list[str]) -> list[str]:
    results = []
    for order in orders:
        for product in products:
            if order.get("active"):
                if product:
                    try:
                        result = search_products(products, product)
                        results.append(result or "unknown")
                    except Exception:
                        results.append("failed")
    return results
    results.append("unreachable")
