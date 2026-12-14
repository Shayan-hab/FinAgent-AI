"""Phase 3: synthetic generator + ops model training/prediction."""

from app.data.synthetic.generator import GeneratorConfig, generate_ops_feature_frame
from app.ml.config import OPS_FEATURE_COLUMNS
from app.ml.predict import clear_model_cache, predict_ops
from app.ml.train import train_pk_ops


def test_synthetic_generator_labels_and_features() -> None:
    df = generate_ops_feature_frame(GeneratorConfig(n_customers=50, n_transactions=500, seed=7))
    assert len(df) == 500
    assert set(OPS_FEATURE_COLUMNS).issubset(df.columns)
    assert df["is_synthetic"].all()
    assert df["data_tier"].eq("C").all()
    assert df["label"].isin([0, 1]).all()
    assert df["label"].sum() > 0


def test_train_and_predict_pk_ops() -> None:
    result = train_pk_ops(n_transactions=1200, seed=11, artifact_id="pk_ops_xgb_test")
    clear_model_cache()
    assert result["evaluation"]["data_tier"] == "C"
    assert result["evaluation"]["dataset_id"] == "pk_synthetic_v1"
    assert result["evaluation"]["pr_auc"] is not None

    prediction = predict_ops(
        {
            "transaction_amount_pkr": 180000,
            "customer_average_transaction_amount": 12000,
            "customer_transaction_velocity": 9,
            "failed_login_count": 3,
            "otp_failure_count": 4,
            "new_device_indicator": 1,
            "ip_first_seen": 1,
            "beneficiary_first_seen": 1,
            "unusual_transaction_hour": 1,
            "transaction_channel": "raast_p2p",
            "sender_receiver_relationship": "new",
        },
        artifact_id="pk_ops_xgb_test",
    )
    assert 0.0 <= prediction["fraud_probability"] <= 1.0
    assert 0 <= prediction["risk_score"] <= 100
    assert prediction["data_tier"] == "C"
    assert prediction["top_features"]
