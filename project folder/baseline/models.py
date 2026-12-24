from dataclasses import dataclass


@dataclass
class Customer:
    customer_id: int
    name: str
    active: bool = True


def customer_label(customer: Customer) -> str:
    return f"{customer.customer_id}:{customer.name}"
