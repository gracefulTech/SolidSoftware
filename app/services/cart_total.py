from app.models import Cart


class CartTotalService:
    """
    Existing system service that calculates how much to charge for a cart.
    We do not reimplement pricing rules here — we only call into this service.
    """

    def calculate_total_cents(self, cart: Cart) -> int:
        if not cart.items:
            return 0

        total = 0
        for item in cart.items:
            total += item.product.price_cents * item.quantity
        return total
