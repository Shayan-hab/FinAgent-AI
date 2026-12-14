"""Tier C Pakistan synthetic transaction + feature generator.

Produces labeled feature rows for ops-model training and optional entity graphs.
All records are synthetic. Channel mix knobs are illustratively shaped by public
SBP aggregate themes — not real bank microdata.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd

from app.data.synthetic.scenarios import (
    AMBIGUOUS_SCENARIO,
    CHANNEL_MIX_LEGIT,
    CHANNEL_TO_RAIL,
    CHANNEL_TO_TYPE,
    FRAUD_SCENARIOS,
    LEGIT_SCENARIO,
    PK_CITIES,
)

CHANNEL_CODES = {c: i for i, c in enumerate(sorted(CHANNEL_MIX_LEGIT))}
RAIL_CODES = {r: i for i, r in enumerate(sorted(set(CHANNEL_TO_RAIL.values())))}
TYPE_CODES = {t: i for i, t in enumerate(sorted(set(CHANNEL_TO_TYPE.values())))}
REL_CODES = {"self": 0, "known": 1, "new": 2, "mule_suspect_rule": 3}


@dataclass
class GeneratorConfig:
    n_customers: int = 400
    n_transactions: int = 8000
    fraud_rate: float = 0.08
    ambiguous_rate: float = 0.03
    seed: int = 42
    generator_version: str = "pk_v1"
    start_time: datetime | None = None


def _choice(rng: np.random.Generator, mapping: dict[str, float]) -> str:
    keys = list(mapping.keys())
    probs = np.array([mapping[k] for k in keys], dtype=float)
    probs = probs / probs.sum()
    return str(rng.choice(keys, p=probs))


def _encode_row(
    *,
    amount_pkr: float,
    avg_amt: float,
    velocity: float,
    account_age_days: float,
    failed_login: int,
    otp_fail: int,
    new_device: int,
    device_first: int,
    ip_first: int,
    beneficiary_first: int,
    unusual_hour: int,
    unusual_loc: int,
    transfer_freq: float,
    beneficiary_count_24h: int,
    previous_suspicious: int,
    channel: str,
    rail: str,
    txn_type: str,
    relationship: str,
    scenario_id: str,
    label: int,
    customer_id: int,
    txn_index: int,
) -> dict[str, Any]:
    deviation = 0.0 if avg_amt <= 0 else (amount_pkr - avg_amt) / max(avg_amt, 1.0)
    return {
        "transaction_amount_pkr": float(amount_pkr),
        "customer_average_transaction_amount": float(avg_amt),
        "customer_transaction_velocity": float(velocity),
        "transaction_amount_deviation": float(deviation),
        "account_age_days": float(account_age_days),
        "failed_login_count": int(failed_login),
        "otp_failure_count": int(otp_fail),
        "new_device_indicator": int(new_device),
        "device_first_seen": int(device_first),
        "ip_first_seen": int(ip_first),
        "beneficiary_first_seen": int(beneficiary_first),
        "unusual_transaction_hour": int(unusual_hour),
        "unusual_location_indicator": int(unusual_loc),
        "account_transfer_frequency": float(transfer_freq),
        "beneficiary_count_24h": int(beneficiary_count_24h),
        "previous_suspicious_activity": int(previous_suspicious),
        "channel_code": CHANNEL_CODES[channel],
        "rail_code": RAIL_CODES[rail],
        "txn_type_code": TYPE_CODES[txn_type],
        "relationship_code": REL_CODES[relationship],
        "transaction_channel": channel,
        "payment_rail": rail,
        "transaction_type": txn_type,
        "sender_receiver_relationship": relationship,
        "scenario_id": scenario_id,
        "label": int(label),
        "customer_idx": int(customer_id),
        "txn_index": int(txn_index),
        "is_synthetic": True,
        "data_tier": "C",
    }


def generate_ops_feature_frame(config: GeneratorConfig | None = None) -> pd.DataFrame:
    """Generate leakage-safe feature rows + labels for pk_ops training."""
    cfg = config or GeneratorConfig()
    rng = np.random.default_rng(cfg.seed)
    start = cfg.start_time or datetime(2025, 1, 1, tzinfo=UTC)

    # Per-customer baselines
    cust_avg = rng.uniform(1500, 45000, size=cfg.n_customers)
    cust_age = rng.integers(30, 3650, size=cfg.n_customers)
    cust_city = [PK_CITIES[i] for i in rng.integers(0, len(PK_CITIES), size=cfg.n_customers)]
    prior_susp = rng.binomial(1, 0.05, size=cfg.n_customers)

    n_fraud = int(cfg.n_transactions * cfg.fraud_rate)
    n_amb = int(cfg.n_transactions * cfg.ambiguous_rate)
    n_legit = cfg.n_transactions - n_fraud - n_amb

    fraud_weights = np.array([s.weight for s in FRAUD_SCENARIOS], dtype=float)
    fraud_weights = fraud_weights / fraud_weights.sum()
    fraud_picks = rng.choice(len(FRAUD_SCENARIOS), size=n_fraud, p=fraud_weights)

    rows: list[dict[str, Any]] = []
    txn_i = 0

    def emit_legit() -> None:
        nonlocal txn_i
        cid = int(rng.integers(0, cfg.n_customers))
        channel = _choice(rng, CHANNEL_MIX_LEGIT)
        rail = CHANNEL_TO_RAIL[channel]
        txn_type = CHANNEL_TO_TYPE[channel]
        avg = float(cust_avg[cid])
        amount = float(max(50.0, rng.normal(avg, avg * 0.25)))
        hour_unusual = int(rng.random() < 0.05)
        rows.append(
            _encode_row(
                amount_pkr=amount,
                avg_amt=avg,
                velocity=float(rng.uniform(0, 4)),
                account_age_days=float(cust_age[cid]),
                failed_login=int(rng.integers(0, 2)),
                otp_fail=0,
                new_device=0,
                device_first=0,
                ip_first=int(rng.random() < 0.08),
                beneficiary_first=int(rng.random() < 0.15),
                unusual_hour=hour_unusual,
                unusual_loc=0,
                transfer_freq=float(rng.uniform(0, 3)),
                beneficiary_count_24h=int(rng.integers(0, 3)),
                previous_suspicious=int(prior_susp[cid]),
                channel=channel,
                rail=rail,
                txn_type=txn_type,
                relationship=rng.choice(["known", "known", "new", "self"]),
                scenario_id=LEGIT_SCENARIO.scenario_id,
                label=0,
                customer_id=cid,
                txn_index=txn_i,
            )
        )
        txn_i += 1

    def emit_fraud(spec_idx: int) -> None:
        nonlocal txn_i
        spec = FRAUD_SCENARIOS[spec_idx]
        cid = int(rng.integers(0, cfg.n_customers))
        avg = float(cust_avg[cid])
        # Scenario-conditioned feature profiles
        if spec.scenario_id == "S1":
            channel, amount = "raast_p2p", avg * float(rng.uniform(4, 12))
            failed, otp, new_dev, rel = 3, 4, 1, "new"
            vel, ben24, hour_u = 8.0, 2, 1
        elif spec.scenario_id == "S2":
            channel, amount = "ibft", avg * float(rng.uniform(3, 9))
            failed, otp, new_dev, rel = 1, 2, 1, "new"
            vel, ben24, hour_u = 3.0, 1, 1
        elif spec.scenario_id == "S3":
            channel, amount = "raast_p2p", avg * float(rng.uniform(2, 6))
            failed, otp, new_dev, rel = 0, 0, 0, "mule_suspect_rule"
            vel, ben24, hour_u = 10.0, int(rng.integers(6, 15)), 0
        elif spec.scenario_id == "S4":
            channel, amount = "raast_p2p", avg * float(rng.uniform(1.5, 4))
            failed, otp, new_dev, rel = 0, 0, 0, "new"
            vel, ben24, hour_u = 12.0, int(rng.integers(3, 8)), 0
        elif spec.scenario_id == "S5":
            channel, amount = "atm", avg * float(rng.uniform(5, 15))
            failed, otp, new_dev, rel = 0, 0, 0, "self"
            vel, ben24, hour_u = 2.0, 0, 1
        elif spec.scenario_id == "S6":
            channel, amount = "mobile_banking", avg * float(rng.uniform(2, 5))
            failed, otp, new_dev, rel = 1, 1, 1, "mule_suspect_rule"
            vel, ben24, hour_u = 6.0, int(rng.integers(4, 10)), 0
        elif spec.scenario_id == "S7":
            channel, amount = "raast_p2m", avg * float(rng.uniform(3, 8))
            failed, otp, new_dev, rel = 0, 1, 1, "new"
            vel, ben24, hour_u = 2.0, 1, 0
        else:  # S8
            channel, amount = "branchless_banking", avg * float(rng.uniform(4, 10))
            failed, otp, new_dev, rel = 0, 0, 1, "new"
            vel, ben24, hour_u = 3.0, 2, 1

        rail = CHANNEL_TO_RAIL[channel]
        txn_type = CHANNEL_TO_TYPE[channel]
        rows.append(
            _encode_row(
                amount_pkr=float(amount),
                avg_amt=avg,
                velocity=float(vel),
                account_age_days=float(cust_age[cid]),
                failed_login=failed,
                otp_fail=otp,
                new_device=new_dev,
                device_first=new_dev,
                ip_first=1 if new_dev or spec.scenario_id in {"S1", "S2"} else 0,
                beneficiary_first=1 if rel in {"new", "mule_suspect_rule"} else 0,
                unusual_hour=hour_u,
                unusual_loc=1 if spec.scenario_id in {"S5", "S8"} else 0,
                transfer_freq=float(vel),
                beneficiary_count_24h=ben24,
                previous_suspicious=int(prior_susp[cid] or rng.random() < 0.3),
                channel=channel,
                rail=rail,
                txn_type=txn_type,
                relationship=rel,
                scenario_id=spec.scenario_id,
                label=1,
                customer_id=cid,
                txn_index=txn_i,
            )
        )
        txn_i += 1

    def emit_ambiguous() -> None:
        nonlocal txn_i
        cid = int(rng.integers(0, cfg.n_customers))
        avg = float(cust_avg[cid])
        channel = _choice(rng, CHANNEL_MIX_LEGIT)
        amount = avg * float(rng.uniform(1.8, 2.6))
        rows.append(
            _encode_row(
                amount_pkr=amount,
                avg_amt=avg,
                velocity=float(rng.uniform(2, 5)),
                account_age_days=float(cust_age[cid]),
                failed_login=1,
                otp_fail=0,
                new_device=0,
                device_first=0,
                ip_first=1,
                beneficiary_first=1,
                unusual_hour=1,
                unusual_loc=0,
                transfer_freq=3.0,
                beneficiary_count_24h=2,
                previous_suspicious=0,
                channel=channel,
                rail=CHANNEL_TO_RAIL[channel],
                txn_type=CHANNEL_TO_TYPE[channel],
                relationship="new",
                scenario_id=AMBIGUOUS_SCENARIO.scenario_id,
                label=0,
                customer_id=cid,
                txn_index=txn_i,
            )
        )
        txn_i += 1

    for _ in range(n_legit):
        emit_legit()
    for idx in fraud_picks:
        emit_fraud(int(idx))
    for _ in range(n_amb):
        emit_ambiguous()

    df = pd.DataFrame(rows)
    # Attach synthetic timestamps (ordered) without leaking future labels
    offsets = rng.integers(0, 60 * 24 * 120, size=len(df))
    df["timestamp"] = [start + timedelta(minutes=int(m)) for m in offsets]
    df = df.sort_values("timestamp").reset_index(drop=True)
    df["generator_version"] = cfg.generator_version
    df["seed"] = cfg.seed
    # Attach city metadata for seeding (not ML features)
    df["province"] = [cust_city[i][0] for i in df["customer_idx"]]
    df["city"] = [cust_city[i][1] for i in df["customer_idx"]]
    df["district"] = [cust_city[i][2] for i in df["customer_idx"]]
    return df


def features_matrix(df: pd.DataFrame, feature_columns: list[str]) -> pd.DataFrame:
    return df[feature_columns].astype(float).copy()
