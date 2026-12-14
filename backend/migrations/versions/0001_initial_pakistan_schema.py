"""Initial Pakistan-aware schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-03-12

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(50), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"])

    op.create_table(
        "customers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("customer_reference", sa.String(64), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("account_status", sa.String(50), nullable=False),
        sa.Column("account_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("customer_risk_category", sa.String(50), nullable=False),
        sa.Column("customer_segment", sa.String(50), nullable=True),
        sa.Column("province", sa.String(100), nullable=True),
        sa.Column("city", sa.String(100), nullable=True),
        sa.Column("district", sa.String(100), nullable=True),
        sa.Column("phone_hash", sa.String(128), nullable=True),
        sa.Column("cnic_hash", sa.String(128), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_customers_customer_reference", "customers", ["customer_reference"], unique=True)

    op.create_table(
        "merchants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("merchant_reference", sa.String(64), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("city", sa.String(100), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_merchants_merchant_reference", "merchants", ["merchant_reference"], unique=True)

    op.create_table(
        "accounts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("customer_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("account_reference", sa.String(64), nullable=False),
        sa.Column("account_type", sa.String(50), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("account_status", sa.String(50), nullable=False),
        sa.Column("available_balance", sa.Numeric(18, 4), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_accounts_customer_id", "accounts", ["customer_id"])
    op.create_index("ix_accounts_account_reference", "accounts", ["account_reference"], unique=True)

    op.create_table(
        "beneficiaries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("customer_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("beneficiary_account_ref", sa.String(64), nullable=False),
        sa.Column("beneficiary_bank_code", sa.String(32), nullable=True),
        sa.Column("display_name", sa.String(255), nullable=True),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.create_index("ix_beneficiaries_customer_id", "beneficiaries", ["customer_id"])
    op.create_index("ix_beneficiaries_beneficiary_account_ref", "beneficiaries", ["beneficiary_account_ref"])

    op.create_table(
        "device_fingerprints",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("customer_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("device_identifier", sa.String(128), nullable=False),
        sa.Column("browser", sa.String(100), nullable=True),
        sa.Column("operating_system", sa.String(100), nullable=True),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_trusted", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.create_index("ix_device_fingerprints_customer_id", "device_fingerprints", ["customer_id"])
    op.create_index("ix_device_fingerprints_device_identifier", "device_fingerprints", ["device_identifier"])

    op.create_table(
        "authentication_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("customer_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("source_ip", sa.String(64), nullable=True),
        sa.Column("device_identifier", sa.String(128), nullable=True),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("event_status", sa.String(50), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("event_metadata", postgresql.JSONB(), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.create_index("ix_authentication_logs_customer_id", "authentication_logs", ["customer_id"])
    op.create_index("ix_authentication_logs_timestamp", "authentication_logs", ["timestamp"])

    op.create_table(
        "transactions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("transaction_reference", sa.String(64), nullable=False),
        sa.Column("customer_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("amount", sa.Numeric(18, 4), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("amount_pkr", sa.Numeric(18, 4), nullable=False),
        sa.Column("transaction_channel", sa.String(50), nullable=False),
        sa.Column("payment_rail", sa.String(50), nullable=False),
        sa.Column("transaction_type", sa.String(50), nullable=False),
        sa.Column("merchant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("merchants.id"), nullable=True),
        sa.Column("beneficiary_account_ref", sa.String(64), nullable=True),
        sa.Column("beneficiary_bank_code", sa.String(32), nullable=True),
        sa.Column("source_ip", sa.String(64), nullable=True),
        sa.Column("device_fingerprint", sa.String(128), nullable=True),
        sa.Column("province", sa.String(100), nullable=True),
        sa.Column("city", sa.String(100), nullable=True),
        sa.Column("district", sa.String(100), nullable=True),
        sa.Column("channel_metadata", postgresql.JSONB(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("transaction_status", sa.String(50), nullable=False),
        sa.Column("risk_category", sa.String(50), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_transactions_transaction_reference", "transactions", ["transaction_reference"], unique=True)
    op.create_index("ix_transactions_customer_id", "transactions", ["customer_id"])
    op.create_index("ix_transactions_account_id", "transactions", ["account_id"])
    op.create_index("ix_transactions_timestamp", "transactions", ["timestamp"])
    op.create_index("ix_transactions_customer_timestamp", "transactions", ["customer_id", "timestamp"])
    op.create_index("ix_transactions_channel", "transactions", ["transaction_channel"])
    op.create_index("ix_transactions_beneficiary", "transactions", ["beneficiary_account_ref"])

    op.create_table(
        "fraud_predictions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("transaction_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("transactions.id"), nullable=False),
        sa.Column("model_name", sa.String(100), nullable=False),
        sa.Column("model_version", sa.String(50), nullable=False),
        sa.Column("data_tier", sa.String(10), nullable=False),
        sa.Column("dataset_id", sa.String(100), nullable=True),
        sa.Column("fraud_probability", sa.Numeric(8, 6), nullable=False),
        sa.Column("risk_score", sa.SmallInteger(), nullable=False),
        sa.Column("predicted_class", sa.String(50), nullable=False),
        sa.Column("feature_explanations", postgresql.JSONB(), nullable=True),
        sa.Column("feature_vector_snapshot", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_fraud_predictions_transaction_id", "fraud_predictions", ["transaction_id"], unique=True)

    op.create_table(
        "investigations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("investigation_reference", sa.String(64), nullable=False),
        sa.Column("transaction_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("transactions.id"), nullable=False),
        sa.Column("customer_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("initial_risk_score", sa.SmallInteger(), nullable=False),
        sa.Column("investigation_status", sa.String(50), nullable=False),
        sa.Column("investigation_risk_level", sa.String(50), nullable=True),
        sa.Column("assigned_analyst_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("langgraph_thread_id", sa.String(128), nullable=True),
        sa.Column("iteration_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_investigations_investigation_reference", "investigations", ["investigation_reference"], unique=True)
    op.create_index("ix_investigations_transaction_id", "investigations", ["transaction_id"])
    op.create_index("ix_investigations_customer_id", "investigations", ["customer_id"])
    op.create_index("ix_investigations_investigation_status", "investigations", ["investigation_status"])

    op.create_table(
        "agent_execution_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("investigation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("investigations.id"), nullable=False),
        sa.Column("agent_name", sa.String(100), nullable=False),
        sa.Column("execution_status", sa.String(50), nullable=False),
        sa.Column("input_summary", postgresql.JSONB(), nullable=True),
        sa.Column("output_summary", postgresql.JSONB(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_agent_execution_logs_investigation_id", "agent_execution_logs", ["investigation_id"])

    op.create_table(
        "evidence_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("investigation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("investigations.id"), nullable=False),
        sa.Column("agent_name", sa.String(100), nullable=False),
        sa.Column("evidence_type", sa.String(100), nullable=False),
        sa.Column("evidence_source", sa.String(100), nullable=False),
        sa.Column("evidence_data", postgresql.JSONB(), nullable=False),
        sa.Column("evidence_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confidence", sa.Numeric(4, 3), nullable=True),
        sa.Column("verification_status", sa.String(50), nullable=False),
    )
    op.create_index("ix_evidence_records_investigation_id", "evidence_records", ["investigation_id"])

    op.create_table(
        "investigation_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("investigation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("investigations.id"), nullable=False),
        sa.Column("report_version", sa.Integer(), nullable=False),
        sa.Column("report_content", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_investigation_reports_investigation_id", "investigation_reports", ["investigation_id"])

    op.create_table(
        "str_drafts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("investigation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("investigations.id"), nullable=False),
        sa.Column("report_version", sa.Integer(), nullable=False),
        sa.Column("report_content", postgresql.JSONB(), nullable=False),
        sa.Column("report_markdown", sa.Text(), nullable=True),
        sa.Column("template_id", sa.String(100), nullable=False),
        sa.Column("report_status", sa.String(50), nullable=False),
        sa.Column("filing_status", sa.String(50), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.UniqueConstraint("investigation_id", "report_version", name="uq_str_draft_version"),
    )
    op.create_index("ix_str_drafts_investigation_id", "str_drafts", ["investigation_id"])

    op.create_table(
        "analyst_decisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("investigation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("investigations.id"), nullable=False),
        sa.Column("analyst_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("decision", sa.String(50), nullable=False),
        sa.Column("comments", sa.Text(), nullable=True),
        sa.Column("previous_report_version", sa.Integer(), nullable=True),
        sa.Column("updated_report_version", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_analyst_decisions_investigation_id", "analyst_decisions", ["investigation_id"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(100), nullable=False),
        sa.Column("resource_id", sa.String(100), nullable=True),
        sa.Column("details", postgresql.JSONB(), nullable=True),
        sa.Column("correlation_id", sa.String(100), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_audit_logs_actor_id", "audit_logs", ["actor_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_timestamp", "audit_logs", ["timestamp"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("analyst_decisions")
    op.drop_table("str_drafts")
    op.drop_table("investigation_reports")
    op.drop_table("evidence_records")
    op.drop_table("agent_execution_logs")
    op.drop_table("investigations")
    op.drop_table("fraud_predictions")
    op.drop_table("transactions")
    op.drop_table("authentication_logs")
    op.drop_table("device_fingerprints")
    op.drop_table("beneficiaries")
    op.drop_table("accounts")
    op.drop_table("merchants")
    op.drop_table("customers")
    op.drop_table("users")
