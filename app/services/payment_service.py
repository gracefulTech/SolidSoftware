from dataclasses import dataclass

from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import (
    Cart,
    CartItem,
    CartStatus,
    Payment,
    PaymentDetails,
    PaymentStatus,
    User,
)
from app.providers.payment_provider import ChargeRequest, PaymentProvider
from app.services.cart_total import CartTotalService


class PaymentError(Exception):
    """Domain error raised when a payment cannot be started."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class StartPaymentCommand:
    cart_id: int
    user_id: int


class PaymentService:
    def __init__(
        self,
        payment_provider: PaymentProvider,
        cart_total_service: CartTotalService | None = None,
    ):
        self._provider = payment_provider
        self._cart_total_service = cart_total_service or CartTotalService()

    def start_payment(self, command: StartPaymentCommand) -> Payment:
        user = db.session.get(User, command.user_id)
        if user is None:
            raise PaymentError("User not found", status_code=404)

        cart = (
            db.session.query(Cart)
            .options(joinedload(Cart.items).joinedload(CartItem.product))
            .filter(Cart.id == command.cart_id)
            .one_or_none()
        )
        if cart is None:
            raise PaymentError("Cart not found", status_code=404)

        if cart.user_id != command.user_id:
            raise PaymentError("Cart does not belong to user", status_code=403)

        if cart.status == CartStatus.CHECKED_OUT:
            raise PaymentError("Cart is already checked out", status_code=409)

        if not cart.items:
            raise PaymentError("Cart is empty", status_code=400)

        existing_success = (
            db.session.query(Payment)
            .filter(
                Payment.cart_id == cart.id,
                Payment.status == PaymentStatus.SUCCEEDED,
            )
            .one_or_none()
        )
        if existing_success is not None:
            raise PaymentError("Cart has already been paid", status_code=409)

        payment_details = (
            db.session.query(PaymentDetails)
            .filter(PaymentDetails.user_id == user.id)
            .one_or_none()
        )
        if payment_details is None:
            raise PaymentError("Payment details not found for user", status_code=400)

        amount_cents = self._cart_total_service.calculate_total_cents(cart)
        if amount_cents <= 0:
            raise PaymentError("Payment total must be greater than zero", status_code=400)

        payment = Payment(
            cart_id=cart.id,
            user_id=user.id,
            amount_cents=amount_cents,
            currency="USD",
            status=PaymentStatus.PENDING,
            card_token=payment_details.card_token,
        )
        db.session.add(payment)
        db.session.flush()

        charge_result = self._provider.charge(
            ChargeRequest(
                amount_cents=payment.amount_cents,
                currency=payment.currency,
                card_token=payment.card_token,
                reference=str(payment.id),
            )
        )

        if charge_result.success:
            payment.status = PaymentStatus.SUCCEEDED
            payment.provider_transaction_id = charge_result.transaction_id
            cart.status = CartStatus.CHECKED_OUT
        else:
            payment.status = PaymentStatus.FAILED
            payment.failure_reason = charge_result.failure_reason

        db.session.commit()
        db.session.refresh(payment)
        return payment
