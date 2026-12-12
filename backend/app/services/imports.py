"""CSV preview is read-only; confirmation atomically writes validated records."""

import csv
import hashlib
import io
from datetime import date
from uuid import uuid4

from pydantic import ValidationError
from sqlalchemy import select

from backend.app.models.entities import Category, ImportRecord, Movement, Product, Sale, Supplier
from backend.app.schemas import ProductInput, SaleInput

MAX_BYTES = 5 * 1024 * 1024
INVENTORY_FIELDS = [
    "sku",
    "name",
    "category_id",
    "supplier_id",
    "current_stock",
    "minimum_stock",
    "safety_stock",
    "unit_cost",
    "selling_price",
    "supplier_lead_time_days",
]
SALES_FIELDS = ["product_id", "sale_date", "quantity_sold", "unit_price"]


def validate_csv(db, raw: bytes, kind: str):
    if kind not in ("inventory", "sales"):
        raise ValueError("Choose inventory or sales CSV")
    if len(raw) > MAX_BYTES:
        raise ValueError("CSV exceeds 5 MB limit")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise ValueError("Use UTF-8 CSV") from e
    reader = csv.DictReader(io.StringIO(text))
    required = INVENTORY_FIELDS if kind == "inventory" else SALES_FIELDS
    missing = sorted(set(required) - set(reader.fieldnames or []))
    if missing:
        return {
            "valid": False,
            "errors": [{"row": 1, "message": "Missing columns: " + ", ".join(missing)}],
            "preview": [],
            "rows": [],
            "row_count": 0,
        }
    if set(reader.fieldnames or []) - set(
        required + (["description"] if kind == "inventory" else [])
    ):
        raise ValueError("Unexpected CSV columns")
    errors = []
    rows = []
    seen = set()
    products = set(db.scalars(select(Product.id).where(Product.archived.is_(False))))
    categories = set(db.scalars(select(Category.id)))
    suppliers = set(db.scalars(select(Supplier.id)))
    for index, row in enumerate(reader, 2):
        if index > 50001:
            raise ValueError("Maximum 50000 rows per import")
        try:
            if None in row or any(
                v is None or not v.strip() for k, v in row.items() if k in required
            ):
                raise ValueError("Missing values or malformed row")
            for k in (
                [
                    "category_id",
                    "supplier_id",
                    "current_stock",
                    "minimum_stock",
                    "safety_stock",
                    "supplier_lead_time_days",
                ]
                if kind == "inventory"
                else ["product_id", "quantity_sold"]
            ):
                row[k] = int(row[k])
            data = (ProductInput if kind == "inventory" else SaleInput).model_validate(row)
            normalized = data.model_dump(mode="json")
            key = (
                normalized["sku"]
                if kind == "inventory"
                else (normalized["product_id"], normalized["sale_date"])
            )
            if key in seen:
                raise ValueError("Duplicate record within upload")
            seen.add(key)
            if kind == "inventory":
                if data.category_id not in categories or data.supplier_id not in suppliers:
                    raise ValueError("Unknown category or supplier")
                if db.scalar(select(Product.id).where(Product.sku == data.sku)):
                    raise ValueError("SKU already exists; import creates new products only")
            else:
                if data.product_id not in products:
                    raise ValueError("Unknown active product reference")
                if data.sale_date > date.today():
                    raise ValueError("Sales date cannot be in the future")
                if db.scalar(
                    select(Sale.id).where(
                        Sale.product_id == data.product_id, Sale.sale_date == data.sale_date
                    )
                ):
                    raise ValueError("Sales record already exists")
            rows.append(normalized)
        except (ValueError, TypeError, ValidationError) as e:
            if len(errors) < 100:
                errors.append(
                    {
                        "row": index,
                        "message": "Invalid typed value"
                        if isinstance(e, ValidationError)
                        else str(e),
                    }
                )
    if not rows and not errors:
        errors.append({"row": 2, "message": "CSV contains no data"})
    return {
        "valid": not errors,
        "errors": errors,
        "preview": rows[:10],
        "rows": rows,
        "row_count": len(rows),
        "policy": "Create only; duplicate records rejected; no automatic corrections.",
    }


def preview_import(db, raw, kind):
    report = validate_csv(db, raw, kind)
    identifier = str(uuid4())
    db.add(
        ImportRecord(
            id=identifier,
            kind=kind,
            checksum=hashlib.sha256(raw).hexdigest(),
            status="preview" if report["valid"] else "invalid",
            payload=report,
        )
    )
    db.commit()
    return {"id": identifier, **{k: v for k, v in report.items() if k != "rows"}}


def confirm_import(db, identifier):
    # Conditional claim prevents two requests applying the same preview.
    from sqlalchemy import update

    record = db.get(ImportRecord, identifier)
    if not record or record.status != "preview":
        raise ValueError("Valid unconfirmed preview required")
    result = db.execute(
        update(ImportRecord)
        .where(ImportRecord.id == identifier, ImportRecord.status == "preview")
        .values(status="confirmed")
    )
    if result.rowcount != 1:
        raise ValueError("Import already confirmed")
    try:
        for row in record.payload["rows"]:
            if record.kind == "inventory":
                data = ProductInput.model_validate(row)
                p = Product(**data.model_dump())
                db.add(p)
                db.flush()
                db.add(
                    Movement(
                        product_id=p.id, quantity=p.current_stock, reason="Confirmed CSV import"
                    )
                )
            else:
                db.add(Sale(**SaleInput.model_validate(row).model_dump()))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"id": identifier, "status": "confirmed", "row_count": record.payload["row_count"]}
