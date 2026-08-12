from dataclasses import dataclass


@dataclass(frozen=True)
class ChargeRequest:
    amount_cents: int
    currency: str
    card_token: str
    reference: str


@dataclass(frozen=True)
class ChargeResult:
    success: bool
    transaction_id: str | None = None
    failure_reason: str | None = None


class PaymentProvider:
    """Abstract payment provider. Production would call Stripe/Adyen/etc."""

    def charge(self, request: ChargeRequest) -> ChargeResult:
        raise NotImplementedError


class MockPaymentProvider(PaymentProvider):
    """
    Deterministic mock:
    - tokens starting with 'tok_fail' are declined
    - everything else succeeds
    """

    def charge(self, request: ChargeRequest) -> ChargeResult:
        if request.amount_cents <= 0:
            return ChargeResult(
                success=False,
                failure_reason="Amount must be positive",
            )

        if request.card_token.startswith("tok_fail"):
            return ChargeResult(
                success=False,
                failure_reason="Card declined by payment provider",
            )

        transaction_id = f"txn_{request.reference}_{request.card_token[-6:]}"
        return ChargeResult(success=True, transaction_id=transaction_id)
