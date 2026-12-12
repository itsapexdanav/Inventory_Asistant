"""All numerical predictions are calculated here, never by a language model."""

import warnings
from datetime import timedelta

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from statsmodels.tsa.holtwinters import ExponentialSmoothing


def features(history, day):
    # Target is excluded: every lag and statistic comes from preceding observations.
    a = np.asarray(history, dtype=float)
    return [
        a[-1],
        a[-7],
        a[-14],
        float(a[-7:].mean()),
        float(a[-14:].std()),
        day.weekday(),
        day.month,
    ]


def predict(model, values, last_date, horizon):
    y = np.asarray(values, dtype=float)
    if len(y) < 7:
        raise ValueError("At least 7 observed days are required")
    if model == "moving_average":
        return np.repeat(float(y[-7:].mean()), horizon)
    if model == "holt_winters":
        if len(y) < 28:
            raise ValueError("Holt-Winters requires 28 days for weekly seasonality")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fit = ExponentialSmoothing(
                y,
                trend="add",
                seasonal="add",
                seasonal_periods=7,
                initialization_method="estimated",
            ).fit(optimized=True)
        return np.maximum(0, np.asarray(fit.forecast(horizon)))
    if model == "random_forest":
        if len(y) < 45:
            raise ValueError("Random Forest requires 45 days")
        first = last_date - timedelta(days=len(y) - 1)
        X = [features(y[:i], first + timedelta(days=i)) for i in range(14, len(y))]
        rf = RandomForestRegressor(
            n_estimators=60, max_depth=8, min_samples_leaf=2, random_state=42, n_jobs=1
        )
        rf.fit(X, y[14:])
        history = list(y)
        result = []
        for step in range(1, horizon + 1):
            value = max(
                0, float(rf.predict([features(history, last_date + timedelta(days=step))])[0])
            )
            result.append(value)
            history.append(value)
        return np.asarray(result)
    raise ValueError("Unknown forecasting model")
