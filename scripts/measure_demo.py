"""Record actual local benchmark evidence using the existing synthetic database."""

import json
import platform
from datetime import datetime, timezone
from time import perf_counter

from backend.app.config import ROOT
from backend.app.database import SessionLocal
from backend.app.services.forecasting import generate_forecast
from backend.app.services.inventory import inventory_summary


def main():
    runs = []
    with SessionLocal() as db:
        summary = inventory_summary(db)
        for horizon in [7, 30]:
            start = perf_counter()
            r = generate_forecast(db, product_id=2, horizon=horizon)
            runs.append(
                {
                    k: r[k]
                    for k in [
                        "id",
                        "product_id",
                        "horizon",
                        "model",
                        "model_comparison",
                        "test_metrics",
                        "total_demand",
                        "validation_days",
                        "test_days",
                    ]
                }
                | {"duration_seconds": round(perf_counter() - start, 4)}
            )
    data = {
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "dataset": "Synthetic seed 42, through 2026-12-11",
        "inventory": {k: v for k, v in summary.items() if k != "products"},
        "forecast_runs": runs,
        "live_gemini_verified": False,
        "langsmith_delivery_verified": False,
    }
    (ROOT / "docs/benchmark_results.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
