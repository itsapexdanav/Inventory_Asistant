"""Non-destructive seed: refuses non-empty product tables to preserve IDs."""

import csv
from datetime import date

from sqlalchemy import func, select

from backend.app.database import SessionLocal
from backend.app.models.entities import Category, Product, Sale, Supplier
from scripts.generate_dataset import CATEGORIES, ROOT, generate


def seed(db):
    if db.scalar(select(func.count()).select_from(Product)):
        return {
            "seeded": False,
            "message": "Existing products preserved; demo seed requires an empty database.",
        }
    if not (ROOT / "data/sample/inventory.csv").exists():
        generate()
    for i, n in enumerate(CATEGORIES, 1):
        if not db.get(Category, i):
            db.add(Category(id=i, name=n))
    for i in range(1, 5):
        if not db.get(Supplier, i):
            db.add(Supplier(id=i, name=f"Demo Supplier {i}"))
    db.flush()
    with (ROOT / "data/sample/inventory.csv").open(encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            for key in [
                "category_id",
                "supplier_id",
                "current_stock",
                "minimum_stock",
                "safety_stock",
                "supplier_lead_time_days",
            ]:
                row[key] = int(row[key])
            db.add(Product(id=i, **row))
    db.flush()
    with (ROOT / "data/sample/historical_sales.csv").open(encoding="utf-8") as f:
        rows = [
            dict(
                product_id=int(r["product_id"]),
                sale_date=date.fromisoformat(r["sale_date"]),
                quantity_sold=int(r["quantity_sold"]),
                unit_price=r["unit_price"],
            )
            for r in csv.DictReader(f)
        ]
    db.bulk_insert_mappings(Sale, rows)
    db.commit()
    return {"seeded": True, "products": 60, "sales": len(rows), "synthetic": True}


if __name__ == "__main__":
    with SessionLocal() as db:
        print(seed(db))
