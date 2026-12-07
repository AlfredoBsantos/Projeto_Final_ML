"""Train the Isolation Forest anomaly detector using the unified 4-feature schema."""

from __future__ import annotations

import json
from pathlib import Path
import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ml.schema import FEATURE_COLUMNS, build_feature_frame

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "demo_transactions.jsonl"
MODEL_PATH = ROOT / "ml" / "anomaly_model.joblib"
METRICS_PATH = ROOT / "ml" / "metrics.json"


def load_jsonl_records(path: Path) -> list[dict]:
    records: list[dict] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def train_and_save(data_path: Path = DATA_PATH) -> dict:
    records = load_jsonl_records(data_path)
    df = build_feature_frame(records)

    pipeline = Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "isolation_forest",
                IsolationForest(
                    n_estimators=200,
                    contamination=0.05,
                    random_state=42,
                ),
            ),
        ]
    )
    pipeline.fit(df)

    preds = pipeline.predict(df)
    scores = pipeline.decision_function(df)
    anomaly_count = int(np.sum(preds == -1))

    metrics = {
        "model_type": "Pipeline(StandardScaler + IsolationForest)",
        "features": FEATURE_COLUMNS,
        "dataset_source": "Public historical Ethereum mempool sample (read-only)",
        "n_samples": int(len(df)),
        "contamination": 0.05,
        "anomalies_detected": anomaly_count,
        "anomaly_rate_pct": round((anomaly_count / len(df)) * 100, 2),
        "score_min": round(float(np.min(scores)), 4),
        "score_median": round(float(np.median(scores)), 4),
        "score_max": round(float(np.max(scores)), 4),
        "feature_medians": {col: round(float(df[col].median()), 4) for col in FEATURE_COLUMNS},
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    summary = train_and_save()
    print(json.dumps(summary, indent=2))
