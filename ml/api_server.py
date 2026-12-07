"""Flask inference API for Ethereum Anomaly Intelligence Pipeline (read-only)."""

from __future__ import annotations

import os
from pathlib import Path
from flask import Flask, jsonify, request
import joblib

from ml.schema import FEATURE_COLUMNS, build_feature_frame

MODEL_PATH = Path(__file__).resolve().parent / "anomaly_model.joblib"


def create_app(model_path: Path = MODEL_PATH) -> Flask:
    app = Flask(__name__)
    model = joblib.load(model_path) if model_path.exists() else None

    @app.get("/health")
    def health():
        return jsonify(
            {
                "status": "ok" if model is not None else "model_missing",
                "features": FEATURE_COLUMNS,
            }
        )

    @app.post("/predict")
    def predict():
        if model is None:
            return jsonify({"error": "Model artifact not loaded."}), 500

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Request body must be a JSON object."}), 400

        try:
            features_df = build_feature_frame([payload])
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        prediction = int(model.predict(features_df)[0])
        score = float(model.decision_function(features_df)[0])

        return jsonify(
            {
                "is_anomaly": prediction == -1,
                "label": prediction,
                "anomaly_score": round(score, 6),
                "features_used": features_df.iloc[0].to_dict(),
            }
        )

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False)
