from flask import Flask, jsonify

from app.api import payments_bp
from app.config import Config
from app.extensions import db
from app.providers import MockPaymentProvider
from app.services import CartTotalService, PaymentService


def create_app(config_object: type[Config] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object or Config)

    db.init_app(app)

    payment_service = PaymentService(
        payment_provider=MockPaymentProvider(),
        cart_total_service=CartTotalService(),
    )
    app.extensions["payment_service"] = payment_service

    app.register_blueprint(payments_bp, url_prefix="/api/v1")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(500)
    def internal_error(_error):
        return jsonify({"error": "Internal server error"}), 500

    return app
