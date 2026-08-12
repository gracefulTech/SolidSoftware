from app.extensions import db
from app.models import Cart, CartItem, CartStatus, Payment, PaymentDetails, PaymentStatus


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_start_payment_success(client, seeded_data):
    response = client.post(
        "/api/v1/payments",
        json={
            "cart_id": seeded_data["cart_id"],
            "user_id": seeded_data["user_id"],
        },
    )

    assert response.status_code == 201
    body = response.get_json()
    payment = body["payment"]

    assert payment["status"] == PaymentStatus.SUCCEEDED
    assert payment["amount_cents"] == seeded_data["expected_amount_cents"]
    assert payment["currency"] == "USD"
    assert payment["provider_transaction_id"] is not None
    assert payment["failure_reason"] is None

    cart = db.session.get(Cart, seeded_data["cart_id"])
    assert cart.status == CartStatus.CHECKED_OUT


def test_start_payment_declined_card(client, app, seeded_data):
    details = (
        db.session.query(PaymentDetails)
        .filter_by(user_id=seeded_data["user_id"])
        .one()
    )
    details.card_token = "tok_fail_insufficient_funds"
    db.session.commit()

    response = client.post(
        "/api/v1/payments",
        json={
            "cart_id": seeded_data["cart_id"],
            "user_id": seeded_data["user_id"],
        },
    )

    assert response.status_code == 402
    payment = response.get_json()["payment"]
    assert payment["status"] == PaymentStatus.FAILED
    assert payment["failure_reason"] == "Card declined by payment provider"

    cart = db.session.get(Cart, seeded_data["cart_id"])
    assert cart.status == CartStatus.OPEN


def test_cannot_pay_already_paid_cart(client, seeded_data):
    first = client.post(
        "/api/v1/payments",
        json={
            "cart_id": seeded_data["cart_id"],
            "user_id": seeded_data["user_id"],
        },
    )
    assert first.status_code == 201

    second = client.post(
        "/api/v1/payments",
        json={
            "cart_id": seeded_data["cart_id"],
            "user_id": seeded_data["user_id"],
        },
    )
    assert second.status_code == 409
    assert second.get_json()["error"] == "Cart is already checked out"


def test_cart_does_not_belong_to_user(client, seeded_data):
    response = client.post(
        "/api/v1/payments",
        json={
            "cart_id": seeded_data["cart_id"],
            "user_id": seeded_data["other_user_id"],
        },
    )
    assert response.status_code == 403
    assert response.get_json()["error"] == "Cart does not belong to user"


def test_empty_cart_rejected(client, app, seeded_data):
    db.session.query(CartItem).filter_by(cart_id=seeded_data["cart_id"]).delete()
    db.session.commit()

    response = client.post(
        "/api/v1/payments",
        json={
            "cart_id": seeded_data["cart_id"],
            "user_id": seeded_data["user_id"],
        },
    )
    assert response.status_code == 400
    assert response.get_json()["error"] == "Cart is empty"


def test_missing_payment_details(client, app, seeded_data):
    db.session.query(PaymentDetails).filter_by(user_id=seeded_data["user_id"]).delete()
    db.session.commit()

    response = client.post(
        "/api/v1/payments",
        json={
            "cart_id": seeded_data["cart_id"],
            "user_id": seeded_data["user_id"],
        },
    )
    assert response.status_code == 400
    assert response.get_json()["error"] == "Payment details not found for user"


def test_cart_not_found(client, seeded_data):
    response = client.post(
        "/api/v1/payments",
        json={"cart_id": 999999, "user_id": seeded_data["user_id"]},
    )
    assert response.status_code == 404
    assert response.get_json()["error"] == "Cart not found"


def test_user_not_found(client, seeded_data):
    response = client.post(
        "/api/v1/payments",
        json={"cart_id": seeded_data["cart_id"], "user_id": 999999},
    )
    assert response.status_code == 404
    assert response.get_json()["error"] == "User not found"


def test_validation_errors(client):
    missing_body = client.post("/api/v1/payments", data="not-json")
    assert missing_body.status_code == 400

    bad_cart = client.post("/api/v1/payments", json={"cart_id": "x", "user_id": 1})
    assert bad_cart.status_code == 400
    assert "cart_id" in bad_cart.get_json()["error"]

    bad_user = client.post("/api/v1/payments", json={"cart_id": 1, "user_id": 0})
    assert bad_user.status_code == 400
    assert "user_id" in bad_user.get_json()["error"]


def test_failed_payment_can_be_retried(client, app, seeded_data):
    details = (
        db.session.query(PaymentDetails)
        .filter_by(user_id=seeded_data["user_id"])
        .one()
    )
    details.card_token = "tok_fail_once"
    db.session.commit()

    failed = client.post(
        "/api/v1/payments",
        json={
            "cart_id": seeded_data["cart_id"],
            "user_id": seeded_data["user_id"],
        },
    )
    assert failed.status_code == 402

    details.card_token = "tok_visa_4242"
    db.session.commit()

    success = client.post(
        "/api/v1/payments",
        json={
            "cart_id": seeded_data["cart_id"],
            "user_id": seeded_data["user_id"],
        },
    )
    assert success.status_code == 201
    assert success.get_json()["payment"]["status"] == PaymentStatus.SUCCEEDED

    payments = db.session.query(Payment).filter_by(cart_id=seeded_data["cart_id"]).all()
    assert len(payments) == 2
    assert {p.status for p in payments} == {
        PaymentStatus.FAILED,
        PaymentStatus.SUCCEEDED,
    }
