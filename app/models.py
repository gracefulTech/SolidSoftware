from datetime import datetime, timezone
from enum import StrEnum

from sqlalchemy import BigInteger, Integer

from app.extensions import db

# SQLite only autoincrements INTEGER PKs; Postgres keeps BIGINT.
BigIntPK = BigInteger().with_variant(Integer, "sqlite")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CartStatus(StrEnum):
    OPEN = "open"
    LOCKED = "locked"
    CHECKED_OUT = "checked_out"


class PaymentStatus(StrEnum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(BigIntPK, primary_key=True)
    email = db.Column(db.String(255), nullable=False, unique=True)
    name = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    carts = db.relationship("Cart", back_populates="user")
    payment_details = db.relationship(
        "PaymentDetails",
        back_populates="user",
        uselist=False,
    )


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(BigIntPK, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    price_cents = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)


class Cart(db.Model):
    __tablename__ = "carts"

    id = db.Column(BigIntPK, primary_key=True)
    user_id = db.Column(BigIntPK, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(db.String(32), nullable=False, default=CartStatus.OPEN)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )

    user = db.relationship("User", back_populates="carts")
    items = db.relationship("CartItem", back_populates="cart", cascade="all, delete-orphan")
    payments = db.relationship("Payment", back_populates="cart")


class CartItem(db.Model):
    __tablename__ = "cart_items"
    __table_args__ = (db.UniqueConstraint("cart_id", "product_id"),)

    id = db.Column(BigIntPK, primary_key=True)
    cart_id = db.Column(BigIntPK, db.ForeignKey("carts.id"), nullable=False)
    product_id = db.Column(BigIntPK, db.ForeignKey("products.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)

    cart = db.relationship("Cart", back_populates="items")
    product = db.relationship("Product")


class PaymentDetails(db.Model):
    __tablename__ = "payment_details"

    id = db.Column(BigIntPK, primary_key=True)
    user_id = db.Column(
        BigIntPK,
        db.ForeignKey("users.id"),
        nullable=False,
        unique=True,
    )
    card_token = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )

    user = db.relationship("User", back_populates="payment_details")


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(BigIntPK, primary_key=True)
    cart_id = db.Column(BigIntPK, db.ForeignKey("carts.id"), nullable=False)
    user_id = db.Column(BigIntPK, db.ForeignKey("users.id"), nullable=False)
    amount_cents = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(3), nullable=False, default="USD")
    status = db.Column(db.String(32), nullable=False, default=PaymentStatus.PENDING)
    card_token = db.Column(db.String(255), nullable=False)
    provider_transaction_id = db.Column(db.String(255))
    failure_reason = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )

    cart = db.relationship("Cart", back_populates="payments")
    user = db.relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "cart_id": self.cart_id,
            "user_id": self.user_id,
            "amount_cents": self.amount_cents,
            "currency": self.currency,
            "status": self.status,
            "provider_transaction_id": self.provider_transaction_id,
            "failure_reason": self.failure_reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
