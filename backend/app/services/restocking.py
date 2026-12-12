"""Purchasing simulation and local drafts; never places supplier orders."""

import math
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select, update

from backend.app.models.entities import ForecastRun, Recommendation
from backend.app.services.forecasting import generate_forecast
from backend.app.services.inventory import require_product


def calculate(stock, daily_demand, lead_time, review_days, safety_stock, unit_cost, as_of):
    if min(stock, daily_demand, lead_time, review_days, safety_stock, unit_cost) < 0:
        raise ValueError("Nonnegative inventory inputs required")
    # Protection period includes lead time + review period once, with fixed safety units.
    reorder = math.ceil(daily_demand * lead_time + safety_stock)
    target = math.ceil(daily_demand * (lead_time + review_days) + safety_stock)
    quantity = max(0, target - stock)
    coverage = stock / daily_demand if daily_demand > 0 else None
    return {
        "current_stock": stock,
        "daily_demand": round(daily_demand, 3),
        "lead_time": lead_time,
        "review_days": review_days,
        "protection_period": lead_time + review_days,
        "safety_stock": safety_stock,
        "inventory_position": stock,
        "reorder_point": reorder,
        "target_inventory": target,
        "recommended_quantity": quantity,
        "estimated_cost": str((Decimal(str(unit_cost)) * quantity).quantize(Decimal(".01"))),
        "coverage_days": round(coverage, 2) if coverage is not None else None,
        "stockout_date": (as_of + timedelta(days=math.floor(coverage))).isoformat()
        if coverage is not None
        else None,
        "priority": "urgent"
        if coverage is not None and coverage < lead_time
        else ("review" if quantity > 0 else "healthy"),
        "expedite": coverage is not None and coverage < lead_time,
        "assumptions": [
            "Incoming stock and backorders are assumed zero.",
            "Safety stock is a fixed user-configured unit buffer.",
            "Protection period = lead time + review days.",
            "Coverage is calculated from mean forecasted daily sales.",
        ],
    }


def forecast_for(db, pid, horizon):
    f = db.scalars(
        select(ForecastRun)
        .where(ForecastRun.product_id == pid)
        .order_by(ForecastRun.created_at.desc())
    ).first()
    # Re-evaluate after sales changes; reuse only a matching complete input boundary.
    from backend.app.services.forecasting import prepare_series, series_fingerprint

    dates, values, _ = prepare_series(db, pid)
    if (
        f
        and f.payload["horizon"] == horizon
        and f.payload.get("data_fingerprint") == series_fingerprint(dates, values)
        and f.payload["history"]
        == [{"date": d.isoformat(), "quantity": v} for d, v in zip(dates[-90:], values[-90:])]
    ):
        return f.payload
    return generate_forecast(db, product_id=pid, horizon=horizon)


def create_recommendation(db, pid, horizon=30):
    p = require_product(db, pid)
    forecast = forecast_for(db, pid, horizon)
    as_of = date.fromisoformat(forecast["history"][-1]["date"])
    result = calculate(
        p.current_stock,
        forecast["total_demand"] / horizon,
        p.supplier_lead_time_days,
        horizon,
        p.safety_stock,
        p.unit_cost,
        as_of,
    )
    identifier = str(uuid4())
    payload = {
        "id": identifier,
        "product_id": pid,
        "name": p.name,
        "forecast_id": forecast["id"],
        "forecast_demand": forecast["total_demand"],
        **result,
        "status": "pending",
        "as_of": as_of.isoformat(),
    }
    db.add(
        Recommendation(id=identifier, product_id=pid, forecast_id=forecast["id"], payload=payload)
    )
    db.commit()
    return payload


def decide(db, identifier, decision, confirm):
    if not confirm:
        raise ValueError("Explicit human confirmation required")
    record = db.get(Recommendation, identifier)
    if not record:
        raise ValueError("Recommendation not found")
    changed = db.execute(
        update(Recommendation)
        .where(Recommendation.id == identifier, Recommendation.status == "pending")
        .values(status=decision)
    )
    if changed.rowcount != 1:
        raise ValueError("Recommendation already decided")
    db.commit()
    return {
        "id": identifier,
        "status": decision,
        "message": "Local draft saved; no purchase placed."
        if decision == "approved"
        else "Draft rejected.",
    }


def scenario(db, pid, horizon, demand_change, lead_time=None, safety_stock=None):
    p = require_product(db, pid)
    f = forecast_for(db, pid, horizon)
    daily = f["total_demand"] / horizon
    as_of = date.fromisoformat(f["history"][-1]["date"])
    original = calculate(
        p.current_stock,
        daily,
        p.supplier_lead_time_days,
        horizon,
        p.safety_stock,
        p.unit_cost,
        as_of,
    )
    adjusted = calculate(
        p.current_stock,
        daily * (1 + demand_change / 100),
        p.supplier_lead_time_days if lead_time is None else lead_time,
        horizon,
        p.safety_stock if safety_stock is None else safety_stock,
        p.unit_cost,
        as_of,
    )
    return {
        "simulation": True,
        "original": original,
        "adjusted": adjusted,
        "cost_difference": str(
            Decimal(adjusted["estimated_cost"]) - Decimal(original["estimated_cost"])
        ),
        "inventory_modified": False,
    }
