from app.providers.payment_provider import ChargeRequest, MockPaymentProvider, PaymentProvider
from app.services.cart_total import CartTotalService
from app.models import Cart


def test_mock_provider_rejects_non_positive_amount():
    result = MockPaymentProvider().charge(
        ChargeRequest(
            amount_cents=0,
            currency="USD",
            card_token="tok_visa_4242",
            reference="1",
        )
    )
    assert result.success is False
    assert result.failure_reason == "Amount must be positive"


def test_base_provider_is_abstract():
    try:
        PaymentProvider().charge(
            ChargeRequest(1, "USD", "tok", "1")
        )
        assert False, "Expected NotImplementedError"
    except NotImplementedError:
        pass


def test_cart_total_empty_cart():
    cart = Cart(user_id=1, status="open")
    cart.items = []
    assert CartTotalService().calculate_total_cents(cart) == 0
