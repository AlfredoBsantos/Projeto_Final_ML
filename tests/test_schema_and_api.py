from pathlib import Path
import joblib
import pytest

from ml.api_server import create_app
from ml.schema import FEATURE_COLUMNS, build_feature_frame, normalize_transaction_features
from ml.train import MODEL_PATH, train_and_save


@pytest.fixture(scope="module")
def trained_model_path() -> Path:
    train_and_save()
    assert MODEL_PATH.exists()
    return MODEL_PATH


def test_schema_accepts_both_gas_limit_and_gasLimit_and_computes_priority_fee():
    raw_mempool = {
        "value": "232790000000000000",
        "gasLimit": 325008,
        "gasPrice": "10012578380",
        "baseFeePerGas": "4286104235",
        "inputData": "0x7ff36ab500000000000000000000",
    }
    normalized = normalize_transaction_features(raw_mempool)
    assert list(normalized.keys()) == FEATURE_COLUMNS
    assert normalized["gas_limit"] == 325008.0
    assert normalized["priority_fee"] == pytest.approx(5.726474, rel=1e-4)
    assert normalized["value"] == pytest.approx(0.23279, rel=1e-4)
    assert normalized["input_data_size"] == len(raw_mempool["inputData"])


def test_training_and_api_share_exact_feature_schema(trained_model_path: Path):
    model = joblib.load(trained_model_path)
    assert list(model.feature_names_in_) == FEATURE_COLUMNS

    app = create_app(trained_model_path)
    client = app.test_client()

    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.get_json()["features"] == FEATURE_COLUMNS

    # Test with explicit snake_case + priority_fee
    resp1 = client.post(
        "/predict",
        json={
            "value": 0.15,
            "gas_limit": 210000,
            "priority_fee": 2.5,
            "input_data_size": 266,
        },
    )
    assert resp1.status_code == 200
    body1 = resp1.get_json()
    assert isinstance(body1["is_anomaly"], bool)
    assert set(body1["features_used"].keys()) == set(FEATURE_COLUMNS)

    # Test with raw camelCase gasLimit + gasPrice/baseFeePerGas
    resp2 = client.post(
        "/predict",
        json={
            "value": "5000000000000000000",
            "gasLimit": 950000,
            "gasPrice": "45000000000",
            "baseFeePerGas": "5000000000",
            "input_data_size": 1800,
        },
    )
    assert resp2.status_code == 200
    body2 = resp2.get_json()
    assert body2["features_used"]["priority_fee"] == pytest.approx(40.0)


def test_api_rejects_missing_priority_fee_and_negative_values(trained_model_path: Path):
    app = create_app(trained_model_path)
    client = app.test_client()

    bad1 = client.post(
        "/predict",
        json={"value": 0.1, "gas_limit": 21000, "input_data_size": 10},
    )
    assert bad1.status_code == 400

    bad2 = client.post(
        "/predict",
        json={"value": -1, "gas_limit": 21000, "priority_fee": 2, "input_data_size": 10},
    )
    assert bad2.status_code == 400


def test_feature_frame_column_order():
    df = build_feature_frame(
        [{"value": 0.0, "gas_limit": 21000, "priority_fee": 1.5, "input_data_size": 0}]
    )
    assert list(df.columns) == FEATURE_COLUMNS
