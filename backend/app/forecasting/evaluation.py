"""Chronological train/validation/test evaluation and validation-only selection."""

from datetime import timedelta

import numpy as np

from backend.app.forecasting.models import predict

MODELS = ["moving_average", "holt_winters", "random_forest"]


def metrics(actual, predicted):
    a = np.asarray(actual, dtype=float)
    p = np.asarray(predicted, dtype=float)
    if len(a) != len(p) or not len(a):
        raise ValueError("Aligned non-empty arrays required")
    return {
        "mae": round(float(np.abs(a - p).mean()), 4),
        "rmse": round(float(np.sqrt(np.square(a - p).mean())), 4),
        "wape": round(float(np.abs(a - p).sum() / a.sum()), 4) if a.sum() > 0 else None,
    }


def evaluate(values, last_date, horizon):
    y = np.asarray(values, dtype=float)
    if len(y) < 14:
        raise ValueError("At least 14 contiguous daily observations required for validation")
    # Two held-out blocks where sufficient history exists. No shuffling or future actuals.
    block = min(horizon, max(3, len(y) // 5), 30)
    test_size = block if len(y) >= 90 else 0
    validation_end = len(y) - test_size
    train_end = validation_end - block
    training = y[:train_end]
    actual = y[train_end:validation_end]
    scores = []
    failures = []
    for model in MODELS:
        try:
            predictions = predict(
                model, training, last_date - timedelta(days=len(y) - train_end), block
            )
            if not np.isfinite(predictions).all():
                raise ValueError("Non-finite model predictions")
            scores.append({"model": model, **metrics(actual, predictions)})
        except (ValueError, RuntimeError, np.linalg.LinAlgError) as e:
            failures.append(f"{model}: {str(e)[:150]}")
    if not scores:
        raise ValueError("No eligible forecasting model")
    selected = min(scores, key=lambda m: (m["mae"], m["rmse"]))["model"]
    test_metrics = None
    if test_size:
        test_prediction = predict(
            selected, y[:validation_end], last_date - timedelta(days=test_size), test_size
        )
        test_metrics = metrics(y[validation_end:], test_prediction)
    final = predict(selected, y, last_date, horizon)
    return {
        "model": selected,
        "model_comparison": scores,
        "test_metrics": test_metrics,
        "validation_days": block,
        "test_days": test_size,
        "train_days": train_end,
        "predictions": [round(float(max(0, p)), 3) for p in final],
        "warnings": failures,
    }
