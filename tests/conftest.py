import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Cart, CartItem, CartStatus, PaymentDetails, Product, User


@pytest.fixture()
def app():
    application = create_app(TestConfig)

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture(autouse=True)
def app_context(app):
    with app.app_context():
        yield


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def seeded_data(app):
    user = User(email="alice@example.com", name="Alice")
    other_user = User(email="bob@example.com", name="Bob")
    product = Product(name="Keyboard", price_cents=4999)
    db.session.add_all([user, other_user, product])
    db.session.flush()

    cart = Cart(user_id=user.id, status=CartStatus.OPEN)
    db.session.add(cart)
    db.session.flush()

    db.session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=2))
    db.session.add(PaymentDetails(user_id=user.id, card_token="tok_visa_4242"))
    db.session.commit()

    return {
        "user_id": user.id,
        "other_user_id": other_user.id,
        "cart_id": cart.id,
        "product_id": product.id,
        "expected_amount_cents": 9998,
    }
