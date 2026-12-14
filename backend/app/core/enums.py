"""Shared enumerations for Pakistan banking domain."""

from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "admin"
    FRAUD_ANALYST = "fraud_analyst"
    INVESTIGATOR = "investigator"
    VIEWER = "viewer"


class TransactionChannel(StrEnum):
    RAAST_P2P = "raast_p2p"
    RAAST_P2M = "raast_p2m"
    IBFT = "ibft"
    MOBILE_BANKING = "mobile_banking"
    INTERNET_BANKING = "internet_banking"
    BRANCHLESS_BANKING = "branchless_banking"
    ATM = "atm"
    POS = "pos"
    ECOMMERCE = "ecommerce"
    BILL_PAYMENT = "bill_payment"
    MOBILE_TOPUP = "mobile_topup"
    CASH_DEPOSIT = "cash_deposit"
    CASH_WITHDRAWAL = "cash_withdrawal"


class PaymentRail(StrEnum):
    RAAST = "raast"
    ONE_LINK = "1link"
    BANK_APP = "bank_app"
    BANK_WEB = "bank_web"
    BVS_AGENT = "bvs_agent"
    WALLET = "wallet"
    ONE_LINK_ATM = "1link_atm"
    CARD_SCHEME = "card_scheme"
    GATEWAY = "gateway"
    ONE_LINK_BILL = "1link_bill"
    TELCO = "telco"
    BRANCH = "branch"
    CDM = "cdm"


class InvestigationStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    AWAITING_REVIEW = "awaiting_review"
    REINVESTIGATION = "reinvestigation"
    COMPLETED = "completed"
    REJECTED = "rejected"
    ESCALATED = "escalated"
    INCONCLUSIVE = "inconclusive"


class StrReportStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


class FilingStatus(StrEnum):
    NOT_SUBMITTED = "not_submitted"


class AnalystDecisionType(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
    EDIT = "edit"
    REINVESTIGATE = "reinvestigate"
    ESCALATE = "escalate"
    INCONCLUSIVE = "inconclusive"
