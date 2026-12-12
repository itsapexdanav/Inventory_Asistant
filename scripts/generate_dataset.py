"""Reproducible synthetic retail data; not real business observations."""

import csv
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = [
    "Electronics",
    "Computer Accessories",
    "Home Appliances",
    "Office Supplies",
    "Personal Care",
    "Household Products",
]
NAMES = [
    "Bluetooth Speaker",
    "Wireless Mouse",
    "Electric Kettle",
    "Notebook Set",
    "Face Cleanser",
    "Laundry Detergent",
]
END = date(2026, 12, 11)


def generate():
    rng = np.random.default_rng(42)
    target = ROOT / "data/sample"
    target.mkdir(parents=True, exist_ok=True)
    products = []
    sales = []
    for i in range(60):
        group = i % 6
        cost = round(float(rng.uniform(80, 2800)), 2)
        products.append(
            dict(
                sku=f"INV-{i + 1:04}",
                name=NAMES[group] + ("" if i < 6 else f" {i // 6 + 1}"),
                category_id=group + 1,
                supplier_id=i % 4 + 1,
                current_stock=0
                if i % 13 == 0
                else (8 if i % 7 == 0 else int(rng.integers(60, 600))),
                minimum_stock=30,
                safety_stock=15,
                unit_cost=cost,
                selling_price=round(cost * 1.4, 2),
                supplier_lead_time_days=3 + i % 12,
            )
        )
        base = float(rng.uniform(0.4, 18))
        for day in range(730):
            d = END - timedelta(days=729 - day)
            weekly = 1.25 if d.weekday() >= 5 else 0.9
            annual = 1 + 0.25 * np.sin(2 * np.pi * day / 365)
            trend = 1 + (0.3 if i % 3 else -0.25) * day / 730
            festival = 1.65 if d.month in (10, 11) and d.day < 16 else 1
            q = int(rng.poisson(max(0.05, base * weekly * annual * trend * festival)))
            sales.append(
                dict(
                    product_id=i + 1,
                    sale_date=d.isoformat(),
                    quantity_sold=q,
                    unit_price=products[-1]["selling_price"],
                )
            )
    for filename, rows in [("inventory.csv", products), ("historical_sales.csv", sales)]:
        with (target / filename).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return products, sales


if __name__ == "__main__":
    p, s = generate()
    print(f"Generated {len(p)} products and {len(s)} synthetic daily sales rows")
