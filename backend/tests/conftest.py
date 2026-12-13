"""Meaningful isolated API and calculation verification fixtures."""

import os
from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

# Offline test doubles must never use credentials from a developer's root .env.
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGSMITH_API_KEY"] = ""
os.environ["GEMINI_API_KEY"] = ""
os.environ["GROQ_API_KEY"] = ""
os.environ["AGENT_MODE"] = "fallback"
os.environ["LLM_PROVIDER"] = "gemini"
os.environ["CORS_ORIGINS"] = "http://localhost:5173,http://127.0.0.1:5173"


@pytest.fixture
def db_factory(tmp_path, monkeypatch):
    from backend.app.database import Base
    from backend.app.models.entities import Category, Product, Sale, Supplier

    engine = create_engine(
        "sqlite:///" + str(tmp_path / "test.db"), connect_args={"check_same_thread": False}
    )

    @event.listens_for(engine, "connect")
    def fk(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    import backend.app.main as main
    import backend.app.workflows.graph as graph

    monkeypatch.setattr(graph, "SessionLocal", factory)
    monkeypatch.setattr(main, "SessionLocal", factory)
    monkeypatch.setattr(main, "engine", engine)
    with factory() as db:
        db.add(Category(id=1, name="Computer Accessories"))
        db.add(Supplier(id=1, name="Test Supplier"))
        db.flush()
        db.add(
            Product(
                id=1,
                sku="TEST-1",
                name="Wireless Mouse",
                category_id=1,
                supplier_id=1,
                current_stock=3,
                minimum_stock=10,
                safety_stock=5,
                unit_cost=Decimal("100.25"),
                selling_price=Decimal("150.50"),
                supplier_lead_time_days=7,
            )
        )
        db.flush()
        for i in range(120):
            db.add(
                Sale(
                    product_id=1,
                    sale_date=date(2026, 1, 1) + timedelta(days=i),
                    quantity_sold=4 + i % 7,
                    unit_price=Decimal("150.50"),
                )
            )
        db.commit()
    yield factory
    engine.dispose()


@pytest.fixture
def db(db_factory):
    with db_factory() as session:
        yield session


@pytest.fixture
def client(db_factory):
    from fastapi.testclient import TestClient

    from backend.app.database import get_db
    from backend.app.main import app

    def override():
        with db_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
