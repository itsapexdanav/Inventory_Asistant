"""Inventory queries and protected explicit user mutations."""

from decimal import Decimal

from sqlalchemy import func, select

from backend.app.models.entities import Category, Movement, Product, Sale, Supplier
from backend.app.schemas import ProductInput


def product_dict(p, categories=None):
    d = {c.name: getattr(p, c.name) for c in p.__table__.columns}
    for k in ["unit_cost", "selling_price"]:
        d[k] = str(d[k])
    for k in ["created_at", "updated_at"]:
        d[k] = d[k].isoformat() if d[k] else None
    d["status"] = (
        "out"
        if p.current_stock == 0
        else ("low" if p.current_stock <= p.minimum_stock else "healthy")
    )
    if categories:
        d["category"] = categories.get(p.category_id, "")
    return d


def require_product(db, pid):
    p = db.get(Product, pid)
    if p is None or p.archived:
        raise ValueError("Active product not found")
    return p


def save_product(db, data: ProductInput, pid=None):
    if not db.get(Category, data.category_id) or not db.get(Supplier, data.supplier_id):
        raise ValueError("Unknown category or supplier")
    p = require_product(db, pid) if pid else Product()
    old = p.current_stock if pid else 0
    for k, v in data.model_dump().items():
        setattr(p, k, v)
    db.add(p)
    db.flush()
    if p.current_stock != old:
        db.add(
            Movement(
                product_id=p.id,
                quantity=p.current_stock - old,
                reason="User inventory edit" if pid else "Opening balance",
            )
        )
    db.commit()
    return product_dict(p)


def inventory_summary(db):
    products = list(db.scalars(select(Product).where(Product.archived.is_(False))))
    cats = {c.id: c.name for c in db.scalars(select(Category))}
    latest = db.scalar(select(func.max(Sale.sale_date)))
    from datetime import timedelta

    demand = (
        {
            pid: float(q) / 30
            for pid, q in db.execute(
                select(Sale.product_id, func.sum(Sale.quantity_sold))
                .where(Sale.sale_date > latest - timedelta(days=30))
                .group_by(Sale.product_id)
            )
        }
        if latest
        else {}
    )
    records = []
    for p in products:
        d = product_dict(p, cats)
        avg = demand.get(p.id, 0)
        d.update(
            daily_sales=round(avg, 2),
            coverage_days=round(p.current_stock / avg, 1) if avg else None,
            stockout_risk=avg > 0 and p.current_stock / avg < p.supplier_lead_time_days,
            movement="fast" if avg >= 10 else ("slow" if avg < 2 else "steady"),
            overstock=avg > 0 and p.current_stock / avg > 90,
        )
        records.append(d)
    return {
        "total_products": len(products),
        "inventory_value": str(
            sum((p.unit_cost * p.current_stock for p in products), Decimal("0")).quantize(
                Decimal(".01")
            )
        ),
        "low_stock": sum(
            p.current_stock > 0 and p.current_stock <= p.minimum_stock for p in products
        ),
        "out_of_stock": sum(p.current_stock == 0 for p in products),
        "at_risk": sum(r["stockout_risk"] for r in records),
        "products": records,
        "data_as_of": latest.isoformat() if latest else None,
        "synthetic": bool(products) and all(p.sku.startswith("INV-") for p in products),
    }
