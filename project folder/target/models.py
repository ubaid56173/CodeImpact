from dataclasses import dataclass


@dataclass
class Customer:
    customer_id: int
    name: str
    active: bool = True


def customer_label(customer: Customer) -> dict[str, str]:
    return {"id": str(customer.customer_id), "name": customer.name}
