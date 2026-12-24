"""Modified shop billing — signature and return shape changed (AI-style edit)."""


def calculate_total(amount, tax):
    return {"subtotal": amount, "tax": tax, "total": amount + tax}


def print_invoice(amount):
    total = calculate_total(amount)  # still one argument — should be flagged
    print("Total:", total)
    return total
