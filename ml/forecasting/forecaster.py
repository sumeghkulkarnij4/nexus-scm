"""Real ML Demand Forecasting Pipeline: Time-Series Baseline, Random Forest, and XGBoost."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

try:
    from xgboost import XGBRegressor
    HAS_XGBOOST = True
except ImportError:
    XGBRegressor = None
    HAS_XGBOOST = False

from ml.evaluation.metrics import compute_regression_metrics

FEATURE_COLS = [
    "lag_1",
    "lag_2",
    "lag_3",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_std_7",
    "rolling_mean_14",
    "day_of_week",
    "day_of_month",
    "month",
    "is_weekend",
    "trend_idx",
]


def _build_supervised_frame(daily_df: pd.DataFrame) -> pd.DataFrame:
    df = daily_df.sort_values("date").reset_index(drop=True).copy()
    df["date"] = pd.to_datetime(df["date"])
    df["lag_1"] = df["demand"].shift(1)
    df["lag_2"] = df["demand"].shift(2)
    df["lag_3"] = df["demand"].shift(3)
    df["lag_7"] = df["demand"].shift(7)
    df["lag_14"] = df["demand"].shift(14)
    df["rolling_mean_7"] = df["demand"].shift(1).rolling(7).mean()
    df["rolling_std_7"] = df["demand"].shift(1).rolling(7).std().fillna(0.0)
    df["rolling_mean_14"] = df["demand"].shift(1).rolling(14).mean()
    df["day_of_week"] = df["date"].dt.day_of_week
    df["day_of_month"] = df["date"].dt.day
    df["month"] = df["date"].dt.month
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
    df["trend_idx"] = np.arange(len(df), dtype=float)
    return df.dropna().reset_index(drop=True)


def _baseline_predict_series(history: List[float], steps: int) -> List[float]:
    preds: List[float] = []
    buf = list(history)
    for _ in range(steps):
        recent_7 = float(np.mean(buf[-7:])) if len(buf) >= 7 else float(np.mean(buf))
        seasonal = float(buf[-7]) if len(buf) >= 7 else recent_7
        next_val = max(0.0, 0.65 * recent_7 + 0.35 * seasonal)
        preds.append(next_val)
        buf.append(next_val)
    return preds


def _make_single_row_features(history: List[float], target_dt: date, trend_idx: int) -> np.ndarray:
    arr = np.asarray(history, dtype=float)
    lag_1 = arr[-1]
    lag_2 = arr[-2] if len(arr) >= 2 else lag_1
    lag_3 = arr[-3] if len(arr) >= 3 else lag_2
    lag_7 = arr[-7] if len(arr) >= 7 else float(np.mean(arr))
    lag_14 = arr[-14] if len(arr) >= 14 else float(np.mean(arr))
    roll_7 = float(np.mean(arr[-7:])) if len(arr) >= 7 else float(np.mean(arr))
    std_7 = float(np.std(arr[-7:], ddof=1)) if len(arr) >= 7 else 0.0
    roll_14 = float(np.mean(arr[-14:])) if len(arr) >= 14 else float(np.mean(arr))
    dow = target_dt.weekday()
    return np.array(
        [[
            lag_1,
            lag_2,
            lag_3,
            lag_7,
            lag_14,
            roll_7,
            std_7,
            roll_14,
            dow,
            target_dt.day,
            target_dt.month,
            1 if dow >= 5 else 0,
            float(trend_idx),
        ]],
        dtype=float,
    )


def _rf_interval(model: RandomForestRegressor, X_row: np.ndarray, residual_std: float) -> Tuple[float, float, float]:
    tree_preds = np.array([tree.predict(X_row)[0] for tree in model.estimators_], dtype=float)
    mean_pred = float(np.mean(tree_preds))
    q10 = float(np.percentile(tree_preds, 10))
    q90 = float(np.percentile(tree_preds, 90))
    lower = max(0.0, min(q10, mean_pred - 1.28 * residual_std))
    upper = max(mean_pred, max(q90, mean_pred + 1.28 * residual_std))
    return mean_pred, lower, upper


def run_demand_forecast(
    historical_records: List[Dict[str, Any]],
    horizon_days: int = 30,
    preferred_model: str = "auto",
) -> Dict[str, Any]:
    """
    Execute time-ordered train/test split and multi-model demand forecasting.
    `historical_records`: list of {"date": date|str, "demand": float}
    `preferred_model`: "auto" | "random_forest" | "xgboost" | "baseline"
    """
    if not historical_records:
        raise ValueError("No historical demand records available for forecasting.")

    raw_df = pd.DataFrame(historical_records)
    raw_df["date"] = pd.to_datetime(raw_df["date"]).dt.date
    raw_df = raw_df.groupby("date", as_index=False)["demand"].sum().sort_values("date")

    # Fill missing calendar days continuously so lag features reflect exact day offsets
    full_idx = pd.date_range(raw_df["date"].min(), raw_df["date"].max(), freq="D").date
    continuous_df = pd.DataFrame({"date": full_idx}).merge(raw_df, on="date", how="left")
    continuous_df["demand"] = continuous_df["demand"].fillna(0.0).astype(float)

    sup_df = _build_supervised_frame(continuous_df)
    if len(sup_df) < 28:
        raise ValueError(f"Insufficient continuous history ({len(sup_df)} rows after lag construction); need >= 28.")

    # Strict chronological split (no random shuffling -> zero data leakage)
    test_size = min(max(14, int(len(sup_df) * 0.2)), 30)
    train_df = sup_df.iloc[:-test_size].copy()
    test_df = sup_df.iloc[-test_size:].copy()

    X_train = train_df[FEATURE_COLS].to_numpy(dtype=float)
    y_train = train_df["demand"].to_numpy(dtype=float)
    X_test = test_df[FEATURE_COLS].to_numpy(dtype=float)
    y_test = test_df["demand"].to_numpy(dtype=float)

    # 1. Time-Series Seasonal Baseline (walk-forward 1-step using strictly prior values)
    baseline_preds: List[float] = []
    raw_history = continuous_df["demand"].tolist()
    test_start_raw_idx = len(continuous_df) - test_size
    for i in range(test_size):
        hist_slice = raw_history[: test_start_raw_idx + i]
        baseline_preds.append(_baseline_predict_series(hist_slice, 1)[0])
    baseline_metrics = compute_regression_metrics(y_test, baseline_preds)

    # 2. Random Forest Regressor
    rf_model = RandomForestRegressor(
        n_estimators=160,
        max_depth=10,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )
    rf_model.fit(X_train, y_train)
    rf_test_preds = np.clip(rf_model.predict(X_test), 0.0, None)
    rf_metrics = compute_regression_metrics(y_test, rf_test_preds)

    model_results: Dict[str, Dict[str, Any]] = {
        "baseline": {
            "label": "Seasonal Moving-Average Baseline",
            "metrics": baseline_metrics,
            "test_preds": [round(float(x), 2) for x in baseline_preds],
        },
        "random_forest": {
            "label": "Random Forest Regressor",
            "metrics": rf_metrics,
            "test_preds": [round(float(x), 2) for x in rf_test_preds],
        },
    }

    # 3. XGBoost Regressor (if installed)
    xgb_model = None
    if HAS_XGBOOST:
        xgb_model = XGBRegressor(
            n_estimators=180,
            max_depth=5,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=42,
            objective="reg:squarederror",
        )
        xgb_model.fit(X_train, y_train)
        xgb_test_preds = np.clip(xgb_model.predict(X_test), 0.0, None)
        xgb_metrics = compute_regression_metrics(y_test, xgb_test_preds)
        model_results["xgboost"] = {
            "label": "XGBoost Regressor",
            "metrics": xgb_metrics,
            "test_preds": [round(float(x), 2) for x in xgb_test_preds],
        }

    # Select winning or requested model
    requested = preferred_model.lower()
    if requested in model_results:
        chosen_key = requested
    else:
        chosen_key = min(model_results.keys(), key=lambda k: model_results[k]["metrics"]["rmse"])

    chosen_info = model_results[chosen_key]
    chosen_test_preds = np.asarray(chosen_info["test_preds"], dtype=float)
    residual_std = float(np.std(y_test - chosen_test_preds, ddof=1)) if len(y_test) > 1 else 2.0
    residual_std = max(residual_std, 1.0)

    # Validation comparison series (test window actual vs predicted)
    validation_series = []
    test_dates = test_df["date"].dt.date.tolist()
    for dt_val, actual_v, pred_v in zip(test_dates, y_test, chosen_test_preds):
        validation_series.append(
            {
                "date": dt_val.isoformat(),
                "actual": round(float(actual_v), 1),
                "predicted": round(float(pred_v), 1),
            }
        )

    # Refit chosen ML model on full supervised history for production forecast
    X_full = sup_df[FEATURE_COLS].to_numpy(dtype=float)
    y_full = sup_df["demand"].to_numpy(dtype=float)

    full_rf = None
    full_xgb = None
    if chosen_key == "random_forest":
        full_rf = RandomForestRegressor(
            n_estimators=180,
            max_depth=10,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        )
        full_rf.fit(X_full, y_full)
    elif chosen_key == "xgboost" and HAS_XGBOOST:
        full_xgb = XGBRegressor(
            n_estimators=200,
            max_depth=5,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=42,
            objective="reg:squarederror",
        )
        full_xgb.fit(X_full, y_full)

    # Iterative multi-step horizon forecasting
    history_buf = continuous_df["demand"].tolist()
    last_date: date = continuous_df["date"].iloc[-1]
    base_trend_idx = int(sup_df["trend_idx"].iloc[-1]) + 1

    forecast_series = []
    total_predicted = 0.0
    for step in range(horizon_days):
        target_dt = last_date + timedelta(days=step + 1)
        horizon_scale = 1.0 + (step / max(1, horizon_days)) * 0.45

        if chosen_key == "baseline":
            pred_val = _baseline_predict_series(history_buf, 1)[0]
            lower = max(0.0, pred_val - 1.64 * residual_std * horizon_scale)
            upper = pred_val + 1.64 * residual_std * horizon_scale
        elif chosen_key == "random_forest" and full_rf is not None:
            X_next = _make_single_row_features(history_buf, target_dt, base_trend_idx + step)
            pred_val, lower, upper = _rf_interval(full_rf, X_next, residual_std * horizon_scale)
        elif chosen_key == "xgboost" and full_xgb is not None:
            X_next = _make_single_row_features(history_buf, target_dt, base_trend_idx + step)
            pred_val = max(0.0, float(full_xgb.predict(X_next)[0]))
            lower = max(0.0, pred_val - 1.64 * residual_std * horizon_scale)
            upper = pred_val + 1.64 * residual_std * horizon_scale
        else:
            pred_val = _baseline_predict_series(history_buf, 1)[0]
            lower = max(0.0, pred_val - 1.64 * residual_std * horizon_scale)
            upper = pred_val + 1.64 * residual_std * horizon_scale

        pred_val = round(max(0.0, pred_val), 1)
        lower = round(max(0.0, lower), 1)
        upper = round(max(pred_val, upper), 1)
        history_buf.append(pred_val)
        total_predicted += pred_val

        forecast_series.append(
            {
                "date": target_dt.isoformat(),
                "predicted": pred_val,
                "lower_bound": lower,
                "upper_bound": upper,
            }
        )

    historical_tail = [
        {"date": row["date"].isoformat(), "actual": round(float(row["demand"]), 1)}
        for _, row in continuous_df.tail(60).iterrows()
    ]

    model_comparison = [
        {
            "key": k,
            "model": v["label"],
            "mae": v["metrics"]["mae"],
            "rmse": v["metrics"]["rmse"],
            "mape": v["metrics"]["mape"],
            "selected": k == chosen_key,
        }
        for k, v in model_results.items()
    ]

    return {
        "model_key": chosen_key,
        "model_used": chosen_info["label"],
        "horizon_days": horizon_days,
        "train_samples": len(train_df),
        "test_samples": len(test_df),
        "split_method": "Chronological Time-Based Split (No Shuffle / Zero Leakage)",
        "metrics": chosen_info["metrics"],
        "total_predicted_units": round(total_predicted, 1),
        "historical_series": historical_tail,
        "validation_series": validation_series,
        "forecast_series": forecast_series,
        "model_comparison": model_comparison,
    }
