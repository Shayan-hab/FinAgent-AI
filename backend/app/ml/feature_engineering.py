"""Feature engineering documentation and helpers for Pakistan ops features.

All historical features must use only information available before the
transaction timestamp (no future leakage). CNIC and raw phone are excluded.
"""

from __future__ import annotations

FEATURE_DEFINITIONS: dict[str, str] = {
    "transaction_amount_pkr": "Transaction amount normalized to PKR at scoring time",
    "customer_average_transaction_amount": "Mean customer txn amount strictly before current txn",
    "customer_transaction_velocity": "Count of customer txns in recent rolling window before current",
    "transaction_amount_deviation": "(amount - avg) / avg using pre-txn average",
    "account_age_days": "Days since account_created_at until txn timestamp",
    "failed_login_count": "Failed login events in window before txn",
    "otp_failure_count": "OTP failure events in window before txn",
    "new_device_indicator": "1 if device not seen for customer before txn",
    "device_first_seen": "1 if first observation of device for customer before txn",
    "ip_first_seen": "1 if source IP not in customer history before txn",
    "beneficiary_first_seen": "1 if beneficiary account not seen before txn",
    "unusual_transaction_hour": "1 if hour is rare vs customer historical hour distribution",
    "unusual_location_indicator": "1 if city/province rare vs customer history",
    "account_transfer_frequency": "Transfer count in rolling window before txn",
    "beneficiary_count_24h": "Distinct beneficiaries in 24h before txn",
    "previous_suspicious_activity": "Prior investigation/case flags available before txn",
    "channel_code": "Encoded transaction_channel (Raast/IBFT/ATM/...)",
    "rail_code": "Encoded payment_rail",
    "txn_type_code": "Encoded transaction_type",
    "relationship_code": "Encoded sender_receiver_relationship",
}
