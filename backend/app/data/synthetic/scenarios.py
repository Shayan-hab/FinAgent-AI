"""Pakistan fraud scenario definitions for Tier C synthetic data."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScenarioSpec:
    scenario_id: str
    name: str
    description: str
    label: int  # 1 = suspicious/fraud-like, 0 = legitimate
    weight: float  # relative sampling weight among fraud scenarios


FRAUD_SCENARIOS: list[ScenarioSpec] = [
    ScenarioSpec(
        "S1",
        "sim_swap_ato",
        "SIM swap / account takeover: OTP failures, new device, sudden transfers",
        1,
        1.2,
    ),
    ScenarioSpec(
        "S2",
        "phishing_unauthorized",
        "Phishing-related unauthorized activity: new beneficiary, odd hour, atypical channel",
        1,
        1.0,
    ),
    ScenarioSpec(
        "S3",
        "mule_account",
        "Mule account flows: high inbound then rapid outbound fan-out",
        1,
        1.0,
    ),
    ScenarioSpec(
        "S4",
        "rapid_successive_transfers",
        "Rapid successive Raast/IBFT transfers in a short window",
        1,
        1.1,
    ),
    ScenarioSpec(
        "S5",
        "unusual_atm_withdrawals",
        "Unusual ATM withdrawals vs customer history",
        1,
        0.9,
    ),
    ScenarioSpec(
        "S6",
        "suspicious_account_network",
        "Suspicious shared-device / dense beneficiary network signals",
        1,
        0.8,
    ),
    ScenarioSpec(
        "S7",
        "new_device_access",
        "First-seen device followed by material payment",
        1,
        1.0,
    ),
    ScenarioSpec(
        "S8",
        "suspicious_branchless",
        "Suspicious branchless banking agent/location anomaly + amount spike",
        1,
        0.9,
    ),
]

LEGIT_SCENARIO = ScenarioSpec(
    "L0",
    "legitimate",
    "Normal Pakistani retail payment behaviour",
    0,
    1.0,
)

AMBIGUOUS_SCENARIO = ScenarioSpec(
    "A0",
    "ambiguous_insufficient_evidence",
    "Unusual but weak signals — label 0 for training; useful for investigation demos",
    0,
    0.5,
)

# Illustrative channel mix inspired by public SBP digital-payment growth
# (aggregates only — not real microdata).
CHANNEL_MIX_LEGIT: dict[str, float] = {
    "raast_p2p": 0.22,
    "raast_p2m": 0.10,
    "ibft": 0.12,
    "mobile_banking": 0.18,
    "internet_banking": 0.06,
    "branchless_banking": 0.08,
    "atm": 0.08,
    "pos": 0.07,
    "ecommerce": 0.03,
    "bill_payment": 0.03,
    "mobile_topup": 0.02,
    "cash_deposit": 0.005,
    "cash_withdrawal": 0.005,
}

CHANNEL_TO_RAIL: dict[str, str] = {
    "raast_p2p": "raast",
    "raast_p2m": "raast",
    "ibft": "1link",
    "mobile_banking": "bank_app",
    "internet_banking": "bank_web",
    "branchless_banking": "bvs_agent",
    "atm": "1link_atm",
    "pos": "card_scheme",
    "ecommerce": "gateway",
    "bill_payment": "1link_bill",
    "mobile_topup": "telco",
    "cash_deposit": "branch",
    "cash_withdrawal": "branch",
}

CHANNEL_TO_TYPE: dict[str, str] = {
    "raast_p2p": "transfer",
    "raast_p2m": "purchase",
    "ibft": "transfer",
    "mobile_banking": "transfer",
    "internet_banking": "transfer",
    "branchless_banking": "transfer",
    "atm": "withdrawal",
    "pos": "purchase",
    "ecommerce": "purchase",
    "bill_payment": "bill",
    "mobile_topup": "topup",
    "cash_deposit": "deposit",
    "cash_withdrawal": "withdrawal",
}

PK_CITIES: list[tuple[str, str, str]] = [
    ("Sindh", "Karachi", "South"),
    ("Punjab", "Lahore", "Central"),
    ("Punjab", "Rawalpindi", "North"),
    ("Islamabad Capital Territory", "Islamabad", "Islamabad"),
    ("Khyber Pakhtunkhwa", "Peshawar", "Peshawar"),
    ("Balochistan", "Quetta", "Quetta"),
    ("Punjab", "Faisalabad", "Faisalabad"),
    ("Punjab", "Multan", "Multan"),
]
