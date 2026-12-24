from models import Customer


def send_customer_messages(customers: list[Customer], messages: list[str]) -> int:
    sent = 0
    for customer in customers:
        for message in messages:
            if customer.active:
                if message:
                    if customer.name:
                        send_message(customer.name, message)
                        sent += 1
    return sent


def send_message(name: str, message: str) -> None:
    """Placeholder used to make the call graph and loop rule visible."""
    return None
