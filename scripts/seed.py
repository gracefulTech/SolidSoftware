"""
Seed sample data for local manual testing against PostgreSQL.

Usage:
  python -m scripts.seed
"""

from app import create_app
from app.extensions import db
from app.models import Cart, CartItem, CartStatus, PaymentDetails, Product, User


def seed() -> None:
    app = create_app()
    with app.app_context():
        db.create_all()

        if db.session.query(User).filter_by(email="alice@example.com").first():
            print("Seed data already present.")
            return

        user = User(email="alice@example.com", name="Alice Example")
        product_a = Product(name="Mechanical Keyboard", price_cents=8999)
        product_b = Product(name="USB-C Cable", price_cents=1299)
        db.session.add_all([user, product_a, product_b])
        db.session.flush()

        cart = Cart(user_id=user.id, status=CartStatus.OPEN)
        db.session.add(cart)
        db.session.flush()

        db.session.add_all(
            [
                CartItem(cart_id=cart.id, product_id=product_a.id, quantity=1),
                CartItem(cart_id=cart.id, product_id=product_b.id, quantity=2),
                PaymentDetails(user_id=user.id, card_token="tok_visa_4242"),
            ]
        )
        db.session.commit()

        print("Seeded successfully.")
        print(f"  user_id={user.id}")
        print(f"  cart_id={cart.id}")
        print("  expected total cents = 8999 + 2*1299 = 11597")
        print('  POST /api/v1/payments {"cart_id": %s, "user_id": %s}' % (cart.id, user.id))


if __name__ == "__main__":
    seed()
