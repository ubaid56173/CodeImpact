"""Baseline shop billing module used in the proposal example."""


def calculate_total(amount):
    return amount * 1.0


def print_invoice(amount):
    total = calculate_total(amount)
    print("Total:", total)
    return total
