import pytest
from sqlalchemy import func, select

from backend.app.models.entities import Sale
from backend.app.services.imports import confirm_import, preview_import, validate_csv

HEADER = "product_id,sale_date,quantity_sold,unit_price\n"


@pytest.mark.parametrize(
    "body,message",
    [
        ("1,2026-05-01,-1,10", "Invalid typed value"),
        ("999,2026-05-01,1,10", "Unknown active product reference"),
        ("1,bad-date,1,10", "Invalid typed value"),
        ("1,2026-05-01,,10", "Missing values"),
        ("1,2026-01-01,1,10", "already exists"),
        ("1,2026-05-01,1,10\n1,2026-05-01,1,10", "Duplicate record"),
    ],
)
def test_csv_rejects_invalid_rows(db, body, message):
    report = validate_csv(db, (HEADER + body).encode(), "sales")
    assert not report["valid"] and any(message in e["message"] for e in report["errors"])


def test_confirm_once_and_preview_is_read_only(db):
    before = db.scalar(select(func.count()).select_from(Sale))
    preview = preview_import(db, (HEADER + "1,2026-05-01,2,10").encode(), "sales")
    assert preview["valid"] and db.scalar(select(func.count()).select_from(Sale)) == before
    assert confirm_import(db, preview["id"])["status"] == "confirmed"
    with pytest.raises(ValueError):
        confirm_import(db, preview["id"])
    assert db.scalar(select(func.count()).select_from(Sale)) == before + 1


def test_upload_limit_and_encoding(db):
    with pytest.raises(ValueError):
        validate_csv(db, b"x" * (5 * 1024 * 1024 + 1), "sales")
    with pytest.raises(ValueError):
        validate_csv(db, b"\xff", "sales")
    assert not validate_csv(db, b"name\nMouse", "inventory")["valid"]


def test_import_requires_explicit_confirmation(client):
    response = client.post(
        "/api/v1/data/preview/sales",
        files={"file": ("sales.csv", (HEADER + "1,2026-05-01,2,10").encode(), "text/csv")},
    )
    identifier = response.json()["id"]
    assert client.post(f"/api/v1/data/imports/{identifier}/confirm").status_code == 422
    assert client.post(f"/api/v1/data/imports/{identifier}/confirm?confirm=true").status_code == 200
