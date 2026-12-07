"""Unified inference and training schema for Ethereum Anomaly Intelligence Pipeline.

Resolves the historical mismatch between the exploratory notebook
(value, gasLimit, priority_fee, input_data_size) and the original Flask API
(value, gas_limit, input_data_size).
"""

from __future__ import annotations

from typing import Any, Mapping
import pandas as pd

FEATURE_COLUMNS: list[str] = [
    "value",
    "gas_limit",
    "priority_fee",
    "input_data_size",
]

WEI_PER_ETH = 1e18
WEI_PER_GWEI = 1e9


def _to_float(raw: Any, field_name: str, default: float | None = None) -> float:
    if raw is None or raw == "":
        if default is not None:
            return default
        raise ValueError(f"Missing required numeric field: '{field_name}'")
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid numeric value for '{field_name}': {raw!r}") from exc
    if val < 0:
        raise ValueError(f"Field '{field_name}' must be non-negative, got {val}")
    return val


def normalize_transaction_features(record: Mapping[str, Any]) -> dict[str, float]:
    """Normalize a raw mempool record or API payload into the unified 4-feature schema.

    Accepts both snake_case (`gas_limit`) and camelCase (`gasLimit`) keys.
    Computes `priority_fee` (in Gwei) from `gasPrice` and `baseFeePerGas` when
    not explicitly provided.
    """
    if not isinstance(record, Mapping):
        raise ValueError("Input record must be a JSON object / mapping.")

    # 1. value (ETH) — converts Wei strings/large ints automatically
    raw_value = record.get("value", 0.0)
    value_num = _to_float(raw_value, "value", default=0.0)
    if isinstance(raw_value, str) and value_num >= 1e12:
        value_eth = value_num / WEI_PER_ETH
    elif value_num >= 1e12:
        value_eth = value_num / WEI_PER_ETH
    else:
        value_eth = value_num

    # 2. gas_limit (accepts both gas_limit and gasLimit)
    raw_gas_limit = record.get("gas_limit", record.get("gasLimit"))
    gas_limit = _to_float(raw_gas_limit, "gas_limit")

    # 3. priority_fee (Gwei) — explicit or computed from gasPrice - baseFeePerGas
    if "priority_fee" in record and record["priority_fee"] is not None:
        priority_fee = _to_float(record["priority_fee"], "priority_fee")
    elif "gasPrice" in record or "gas_price" in record:
        gas_price_raw = _to_float(
            record.get("gasPrice", record.get("gas_price")), "gasPrice", default=0.0
        )
        base_fee_raw = _to_float(
            record.get("baseFeePerGas", record.get("base_fee_per_gas")),
            "baseFeePerGas",
            default=0.0,
        )
        diff = max(0.0, gas_price_raw - base_fee_raw)
        # Convert Wei to Gwei when raw values look like Wei
        priority_fee = diff / WEI_PER_GWEI if gas_price_raw >= 1e6 else diff
    else:
        raise ValueError(
            "Missing 'priority_fee' (or 'gasPrice' + 'baseFeePerGas' to compute it)."
        )

    # 4. input_data_size (bytes/hex length)
    if "input_data_size" in record and record["input_data_size"] is not None:
        input_data_size = _to_float(record["input_data_size"], "input_data_size")
    elif "inputData" in record:
        input_data_size = float(len(str(record["inputData"])))
    else:
        raise ValueError("Missing 'input_data_size' (or 'inputData').")

    return {
        "value": round(value_eth, 8),
        "gas_limit": round(gas_limit, 2),
        "priority_fee": round(priority_fee, 6),
        "input_data_size": round(input_data_size, 2),
    }


def build_feature_frame(records: list[Mapping[str, Any]]) -> pd.DataFrame:
    """Build a strictly ordered pandas DataFrame ready for training or inference."""
    normalized = [normalize_transaction_features(r) for r in records]
    return pd.DataFrame(normalized, columns=FEATURE_COLUMNS)
