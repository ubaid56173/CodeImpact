def calculate_total(amount: float, tax: float) -> dict[str, float]:
    return {"total": amount + tax}


def checkout(amount: float) -> float:
    return calculate_total(amount)
