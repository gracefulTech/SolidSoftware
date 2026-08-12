from flask import Blueprint, current_app, jsonify, request

from app.services.payment_service import PaymentError, StartPaymentCommand

payments_bp = Blueprint("payments", __name__)


@payments_bp.post("/payments")
def start_payment():
    """
    Start payment for a cart.

    Request JSON:
      {
        "cart_id": <int>,
        "user_id": <int>
      }
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be JSON"}), 400

    cart_id = payload.get("cart_id")
    user_id = payload.get("user_id")

    if not _is_positive_int(cart_id):
        return jsonify({"error": "cart_id must be a positive integer"}), 400
    if not _is_positive_int(user_id):
        return jsonify({"error": "user_id must be a positive integer"}), 400

    payment_service = current_app.extensions["payment_service"]

    try:
        payment = payment_service.start_payment(
            StartPaymentCommand(cart_id=int(cart_id), user_id=int(user_id))
        )
    except PaymentError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    status_code = 201 if payment.status == "succeeded" else 402
    return jsonify({"payment": payment.to_dict()}), status_code


def _is_positive_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0
