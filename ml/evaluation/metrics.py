"""Evaluation metrics for demand forecasting models."""
import math
from typing import Sequence
import numpy as np


def compute_regression_metrics(y_true: Sequence[float], y_pred: Sequence[float]) -> dict:
    """
    Compute MAE, RMSE, and safe MAPE.
    Zero actual values are masked from the MAPE denominator; if all actuals are zero,
    symmetric MAPE (sMAPE) is computed as fallback.
    """
    actual = np.asarray(y_true, dtype=float)
    pred = np.asarray(y_pred, dtype=float)

    if actual.size == 0:
        return {"mae": 0.0, "rmse": 0.0, "mape": 0.0}

    errors = actual - pred
    mae = float(np.mean(np.abs(errors)))
    rmse = float(math.sqrt(float(np.mean(errors ** 2))))

    non_zero_mask = np.abs(actual) > 1e-6
    if np.any(non_zero_mask):
        mape = float(np.mean(np.abs(errors[non_zero_mask] / actual[non_zero_mask])) * 100.0)
    else:
        denom = np.abs(actual) + np.abs(pred)
        valid = denom > 1e-6
        if np.any(valid):
            mape = float(np.mean(2.0 * np.abs(errors[valid]) / denom[valid]) * 100.0)
        else:
            mape = 0.0

    return {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape": round(mape, 2),
    }
