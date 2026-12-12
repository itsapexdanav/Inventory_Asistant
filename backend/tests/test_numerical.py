from datetime import date

import numpy as np
import pytest
from sqlalchemy import select

from backend.app.forecasting.evaluation import evaluate, metrics
from backend.app.forecasting.models import features, predict
from backend.app.models.entities import Sale
from backend.app.services.forecasting import prepare_series
from backend.app.services.inventory import inventory_summary
from backend.app.services.restocking import calculate


@pytest.mark.parametrize("model", ["moving_average", "holt_winters", "random_forest"])
def test_constant_and_zero_forecasts(model):
    for level in [0.0, 4.0]:
        y = predict(model, np.repeat(level, 100), date(2026, 1, 1), 7)
        np.testing.assert_allclose(y, level, atol=0.01)
        assert np.isfinite(y).all() and (y >= 0).all()


def test_metrics_and_zero_wape():
    assert metrics([1, 3], [2, 2]) == {"mae": 1.0, "rmse": 1.0, "wape": 0.5}
    assert metrics([0, 0], [0, 0])["wape"] is None
    with pytest.raises(ValueError):
        metrics([], [])


def test_chronological_selection(monkeypatch):
    import backend.app.forecasting.evaluation as module

    calls = []

    def fake(model, y, last, horizon):
        calls.append((model, list(y), last, horizon))
        return np.repeat(y[-1], horizon) + (0 if model == "moving_average" else 10)

    monkeypatch.setattr(module, "predict", fake)
    result = evaluate(np.arange(120), date(2026, 4, 30), 7)
    assert result["model"] == "moving_average"
    assert len(calls[0][1]) == 106  # separate validation and test blocks
    assert calls[0][2] == date(2026, 4, 16)
    assert len(calls[-2][1]) == 113 and len(calls[-1][1]) == 120


def test_features_use_only_supplied_past():
    f = features(list(range(20)), date(2026, 1, 2))
    assert f[0] == 19 and f[1] == 13 and f[2] == 6 and f[3] == 16


def test_insufficient_history_and_model_eligibility():
    with pytest.raises(ValueError):
        evaluate([1] * 13, date.today(), 7)
    r = evaluate([1] * 20, date.today(), 7)
    assert len(r["model_comparison"]) == 1 and r["test_metrics"] is None
    with pytest.raises(ValueError):
        predict("unknown", [1] * 100, date.today(), 7)


def test_missing_dates_not_imputed(db):
    row = db.scalar(select(Sale).where(Sale.sale_date == date(2026, 4, 1)))
    db.delete(row)
    db.commit()
    dates, values, warnings = prepare_series(db, product_id=1)
    assert dates[0] == date(2026, 4, 2) and len(values) == 29
    assert any("excluded" in w for w in warnings)


@pytest.mark.parametrize("demand,expected_qty,coverage", [(5, 175, 4), (0, 0, None)])
def test_restocking_formulas(demand, expected_qty, coverage):
    r = calculate(20, demand, 7, 30, 10, 100, date(2026, 1, 1))
    assert r["recommended_quantity"] == expected_qty and r["coverage_days"] == coverage
    assert r["reorder_point"] == demand * 7 + 10
    assert r["target_inventory"] == demand * 37 + 10
    assert r["expedite"] == (demand > 0)
    with pytest.raises(ValueError):
        calculate(-1, 5, 7, 30, 10, 100, date.today())


def test_inventory_decimal_value_and_risk(db):
    s = inventory_summary(db)
    assert s["inventory_value"] == "300.75" and s["low_stock"] == 1 and s["at_risk"] == 1
