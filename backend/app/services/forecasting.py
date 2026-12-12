import hashlib
import json
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import func, select

from backend.app.forecasting.evaluation import evaluate
from backend.app.models.entities import ForecastPrediction, ForecastRun, Product, Sale


def prepare_series(db, product_id=None, category_id=None):
    query = (
        select(Sale.sale_date, func.sum(Sale.quantity_sold))
        .group_by(Sale.sale_date)
        .order_by(Sale.sale_date)
    )
    if product_id is not None:
        from backend.app.services.inventory import require_product

        require_product(db, product_id)
        query = query.where(Sale.product_id == product_id)
    else:
        ids = list(
            db.scalars(
                select(Product.id).where(
                    Product.category_id == category_id, Product.archived.is_(False)
                )
            )
        )
        if not ids:
            raise ValueError("No active products in category")
        # Every category member needs an observation each day; partial totals are not demand.
        query = query.where(Sale.product_id.in_(ids))
        counts = dict(
            db.execute(
                select(Sale.sale_date, func.count())
                .where(Sale.product_id.in_(ids))
                .group_by(Sale.sale_date)
            ).all()
        )
    rows = list(db.execute(query))
    if not rows:
        raise ValueError("No sales history available")
    warnings = [
        "Observed sales may understate true demand during stockouts. Missing dates are not assumed to be zero."
    ]
    series = []
    dates = []
    for d, q in rows:
        if category_id is not None and counts.get(d) != len(ids):
            series = []
            dates = []
            continue
        if dates and (d - dates[-1]).days != 1:
            series = []
            dates = []
        dates.append(d)
        series.append(float(q))
    if len(series) != len(rows):
        warnings.append(
            "Used only the latest contiguous complete daily segment; earlier gaps were excluded."
        )
    if not dates:
        raise ValueError("No complete daily observations")
    return dates, series, warnings


def series_fingerprint(dates, values):
    return hashlib.sha256(
        json.dumps(
            [(d.isoformat(), v) for d, v in zip(dates, values)], separators=(",", ":")
        ).encode()
    ).hexdigest()


def generate_forecast(db, product_id=None, category_id=None, horizon=30):
    if horizon not in (7, 14, 30, 60, 90):
        raise ValueError("Unsupported horizon")
    dates, values, warnings = prepare_series(db, product_id, category_id)
    result = evaluate(values, dates[-1], horizon)
    identifier = str(uuid4())
    forecasts = [
        {"date": (dates[-1] + timedelta(days=i + 1)).isoformat(), "quantity": q}
        for i, q in enumerate(result.pop("predictions"))
    ]
    payload = {
        "id": identifier,
        "data_fingerprint": series_fingerprint(dates, values),
        "product_id": product_id,
        "category_id": category_id,
        "horizon": horizon,
        **result,
        "history": [
            {"date": d.isoformat(), "quantity": q} for d, q in zip(dates[-90:], values[-90:])
        ],
        "forecast": forecasts,
        "total_demand": round(sum(r["quantity"] for r in forecasts), 3),
        "warnings": warnings + result["warnings"],
        "limitations": [
            "No calibrated uncertainty intervals.",
            "Weekly seasonality is evaluated; annual/festival effects may be missed.",
            "Forecast is anchored to last recorded sales date, not today.",
        ],
    }
    db.add(
        ForecastRun(id=identifier, product_id=product_id, category_id=category_id, payload=payload)
    )
    db.flush()
    db.add_all(
        [
            ForecastPrediction(
                run_id=identifier,
                forecast_date=dates[-1] + timedelta(days=i + 1),
                quantity=r["quantity"],
            )
            for i, r in enumerate(forecasts)
        ]
    )
    db.commit()
    return payload
