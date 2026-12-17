# AAROGEN FINANCE-001 PAYMENT ADAPTER

- `PaymentGatewayAdapter` protocol and `SyntheticPaymentGateway` in `backend/app/services/finance_gateway.py`.
- Supports `create_order`, `verify_payment`, `create_refund`, `sign_webhook`, and `verify_webhook_signature`.
- Raises `RuntimeError` if synthetic adapter is invoked when `ENVIRONMENT == "production"`.
