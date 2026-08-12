-- Payment schema: records every attempt to charge a cart.

CREATE TABLE payments (
    id                      BIGSERIAL PRIMARY KEY,
    cart_id                 BIGINT NOT NULL REFERENCES carts (id),
    user_id                 BIGINT NOT NULL REFERENCES users (id),
    amount_cents            INTEGER NOT NULL CHECK (amount_cents > 0),
    currency                CHAR(3) NOT NULL DEFAULT 'USD',
    status                  VARCHAR(32) NOT NULL DEFAULT 'pending'
                            CHECK (status IN ('pending', 'succeeded', 'failed')),
    card_token              VARCHAR(255) NOT NULL,
    provider_transaction_id VARCHAR(255),
    failure_reason          TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- A cart may be paid successfully only once.
CREATE UNIQUE INDEX uq_payments_cart_succeeded
    ON payments (cart_id)
    WHERE status = 'succeeded';

CREATE INDEX idx_payments_cart_id ON payments (cart_id);
CREATE INDEX idx_payments_user_id ON payments (user_id);
CREATE INDEX idx_payments_status ON payments (status);
