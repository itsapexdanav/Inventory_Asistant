"""Versioned application APIs. Heavy operations run in FastAPI's worker threads."""

import csv
import io
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import BoundedSemaphore
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.agents.definitions import DEFINITIONS
from backend.app.config import ROOT, settings
from backend.app.database import get_db
from backend.app.models.entities import (
    AgentEvent,
    AgentRun,
    Category,
    ChatMessage,
    ChatSession,
    ForecastRun,
    ImportRecord,
    Movement,
    Product,
    Recommendation,
    Sale,
    Supplier,
)
from backend.app.outputs import (
    ForecastResponse,
    ImportResponse,
    ProductPage,
    ProductResponse,
    QueuedRun,
    RunResponse,
)
from backend.app.schemas import (
    DecisionInput,
    ForecastInput,
    PlanInput,
    ProductInput,
    QueryInput,
    ScenarioInput,
)
from backend.app.services.forecasting import generate_forecast
from backend.app.services.imports import MAX_BYTES, confirm_import, preview_import
from backend.app.services.inventory import (
    inventory_summary,
    product_dict,
    require_product,
    save_product,
)
from backend.app.services.restocking import create_recommendation, decide, scenario
from backend.app.workflows.graph import create_run, execute_run
from scripts.seed_database import seed

router = APIRouter(prefix="/api/v1")
DB = Depends(get_db)
executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="inventory-run")
slots = BoundedSemaphore(4)


def row_dict(row):
    return jsonable_encoder({c.name: getattr(row, c.name) for c in row.__table__.columns})


def find(db, model, identifier):
    record = db.get(model, identifier)
    if not record:
        raise HTTPException(404, "Record not found")
    return record


def enqueue(db, data):
    if data.session_id:
        find(db, ChatSession, data.session_id)
    if data.product_id:
        require_product(db, data.product_id)
    if not slots.acquire(blocking=False):
        raise HTTPException(429, "Workflow queue is full; retry shortly")
    try:
        rid = create_run(db, data.query, data.session_id, data.product_id, data.horizon)
        if data.session_id:
            db.add(
                ChatMessage(session_id=data.session_id, role="user", content=data.query, run_id=rid)
            )
            db.commit()
        future = executor.submit(execute_run, rid)
        future.add_done_callback(lambda _: slots.release())
    except Exception:
        slots.release()
        raise
    return {"id": rid, "status": "queued"}


@router.get("/config")
def config_status():
    return {
        "app_name": settings.app_name,
        "version": "0.1.0",
        "currency": "INR",
        "agent_mode": "live"
        if settings.agent_mode == "live"
        or (settings.provider_configured and settings.agent_mode == "auto")
        else "fallback",
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "llm_configured": settings.provider_configured,
        "gemini_configured": bool(settings.gemini_api_key),
        "gemini_model": settings.gemini_model,
        "langsmith_tracing": settings.langsmith_tracing,
        "langsmith_configured": bool(settings.langsmith_api_key),
        "langsmith_project": settings.langsmith_project,
        "synthetic_dataset": "60 products, 6 categories, 730 days, seed 42",
        "environment": settings.app_env,
    }


@router.post("/system/llm-check")
def llm_check():
    from backend.app.agents.provider import create_provider, provider_error_summary

    if not settings.provider_configured:
        return {
            "connected": False,
            "provider": settings.llm_provider,
            "message": "Configure the selected provider in root .env and restart the backend.",
        }
    try:
        response = create_provider().model.invoke(
            "Reply with OK only. This is a connectivity test."
        )
        return {
            "connected": bool(response.content),
            "provider": settings.llm_provider,
            "model": settings.llm_model,
            "message": f"{settings.llm_provider} responded successfully.",
        }
    except Exception as error:
        return {
            "connected": False,
            "provider": settings.llm_provider,
            "message": provider_error_summary(error),
        }


@router.get("/catalog")
def catalog(db: Session = DB):
    return {
        "categories": [row_dict(r) for r in db.scalars(select(Category))],
        "suppliers": [row_dict(r) for r in db.scalars(select(Supplier))],
    }


@router.get("/dashboard")
def dashboard(db: Session = DB):
    s = inventory_summary(db)
    latest = db.scalar(select(func.max(Sale.sale_date)))
    trends = (
        [
            {"date": str(d), "quantity": q}
            for d, q in db.execute(
                select(Sale.sale_date, func.sum(Sale.quantity_sold))
                .where(Sale.sale_date > latest - timedelta(days=60))
                .group_by(Sale.sale_date)
                .order_by(Sale.sale_date)
            )
        ]
        if latest
        else []
    )
    cats = [
        {
            "name": c.name,
            "products": sum(p["category_id"] == c.id for p in s["products"]),
            "value": sum(
                float(p["unit_cost"]) * p["current_stock"]
                for p in s["products"]
                if p["category_id"] == c.id
            ),
        }
        for c in db.scalars(select(Category))
    ]
    return {
        **s,
        "sales_trends": trends,
        "categories": cats,
        "recent_forecasts": [
            r.payload
            for r in db.scalars(
                select(ForecastRun).order_by(ForecastRun.created_at.desc()).limit(3)
            )
        ],
        "recent_recommendations": [
            {**r.payload, "status": r.status}
            for r in db.scalars(
                select(Recommendation).order_by(Recommendation.created_at.desc()).limit(5)
            )
        ],
        "recent_runs": [
            row_dict(r)
            for r in db.scalars(select(AgentRun).order_by(AgentRun.created_at.desc()).limit(5))
        ],
    }


@router.get("/products", response_model=ProductPage)
def products(
    search: str = "",
    category_id: int | None = None,
    status: str | None = None,
    sort: str = "name",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = DB,
):
    s = inventory_summary(db)
    rows = s["products"]
    if search:
        rows = [p for p in rows if search.lower() in (p["name"] + " " + p["sku"]).lower()]
    if category_id:
        rows = [p for p in rows if p["category_id"] == category_id]
    if status:
        rows = [p for p in rows if p["status"] == status]
    if sort not in ["name", "current_stock", "unit_cost", "sku"]:
        raise HTTPException(422, "Unsupported sort")
    rows.sort(key=lambda p: float(p[sort]) if sort == "unit_cost" else p[sort])
    return {
        "items": rows[(page - 1) * page_size : page * page_size],
        "total": len(rows),
        "page": page,
        "page_size": page_size,
    }


@router.get("/products/{pid}", response_model=ProductResponse)
def product(pid: int, db: Session = DB):
    return product_dict(require_product(db, pid))


@router.post("/products", status_code=201, response_model=ProductResponse)
def add_product(data: ProductInput, db: Session = DB):
    return save_product(db, data)


@router.put("/products/{pid}", response_model=ProductResponse)
def edit_product(pid: int, data: ProductInput, db: Session = DB):
    return save_product(db, data, pid)


@router.delete("/products/{pid}")
def archive_product(pid: int, confirm: bool = False, db: Session = DB):
    if not confirm:
        raise HTTPException(422, "Explicit archive confirmation required")
    p = require_product(db, pid)
    p.archived = True
    db.commit()
    return {"id": pid, "archived": True}


@router.get("/products/{pid}/movements")
def movements(pid: int, db: Session = DB):
    find(db, Product, pid)
    return [
        row_dict(r)
        for r in db.scalars(
            select(Movement)
            .where(Movement.product_id == pid)
            .order_by(Movement.created_at.desc())
            .limit(100)
        )
    ]


@router.post("/data/seed")
def seed_data(confirm: bool = False, db: Session = DB):
    if not confirm:
        raise HTTPException(422, "Confirm loading synthetic demonstration data")
    return seed(db)


@router.post("/data/preview/{kind}", response_model=ImportResponse)
def import_preview(kind: str, file: UploadFile = File(...), db: Session = DB):
    raw = file.file.read(MAX_BYTES + 1)
    return preview_import(db, raw, kind)


@router.post("/data/imports/{identifier}/confirm")
def import_confirm(identifier: str, confirm: bool = False, db: Session = DB):
    if not confirm:
        raise HTTPException(422, "Explicit import confirmation required")
    return confirm_import(db, identifier)


@router.get("/data/imports")
def imports(db: Session = DB):
    return [
        {
            "id": r.id,
            "kind": r.kind,
            "status": r.status,
            "created_at": r.created_at,
            "row_count": r.payload["row_count"],
            "errors": r.payload["errors"],
        }
        for r in db.scalars(
            select(ImportRecord).order_by(ImportRecord.created_at.desc()).limit(100)
        )
    ]


@router.get("/data/sample/{kind}")
def sample(kind: str):
    from fastapi.responses import FileResponse

    if kind not in ["inventory", "sales"]:
        raise HTTPException(404, "Sample not found")
    return FileResponse(
        ROOT / "data/sample" / ("inventory.csv" if kind == "inventory" else "historical_sales.csv"),
        media_type="text/csv",
        filename=f"sample_{kind}.csv",
    )


@router.post("/forecasts", status_code=201, response_model=ForecastResponse)
def forecast(data: ForecastInput, db: Session = DB):
    return generate_forecast(db, **data.model_dump())


@router.get("/forecasts", response_model=list[ForecastResponse])
def forecasts(db: Session = DB):
    return [
        r.payload
        for r in db.scalars(select(ForecastRun).order_by(ForecastRun.created_at.desc()).limit(50))
    ]


@router.get("/forecasts/{identifier}", response_model=ForecastResponse)
def get_forecast(identifier: str, db: Session = DB):
    return find(db, ForecastRun, identifier).payload


@router.get("/forecasts/{identifier}/metrics")
def forecast_metrics(identifier: str, db: Session = DB):
    f = find(db, ForecastRun, identifier).payload
    return {
        k: f[k]
        for k in [
            "model",
            "model_comparison",
            "test_metrics",
            "validation_days",
            "test_days",
            "train_days",
        ]
    }


@router.post("/restocking", status_code=201)
def restock(data: PlanInput, db: Session = DB):
    return create_recommendation(db, data.product_id, data.horizon)


@router.get("/restocking")
def recommendations(db: Session = DB):
    return [
        {**r.payload, "status": r.status}
        for r in db.scalars(
            select(Recommendation).order_by(Recommendation.created_at.desc()).limit(100)
        )
    ]


@router.post("/restocking/{identifier}/decision")
def decision(identifier: str, data: DecisionInput, db: Session = DB):
    result = decide(db, identifier, data.decision, data.confirm)
    # Approval gate closes when every recommendation referenced by a run has a decision.
    for run in db.scalars(select(AgentRun).where(AgentRun.status == "awaiting_approval")):
        refs = (
            run.state.get("tool_results", {})
            .get("calculate_restocking", {})
            .get("recommendations", [])
        )
        if not any(db.get(Recommendation, r["id"]).status == "pending" for r in refs):
            run.status = "completed"
            run.state = {**run.state, "approval_status": "reviewed"}
    db.commit()
    return result


@router.post("/scenarios")
def what_if(data: ScenarioInput, db: Session = DB):
    d = data.model_dump()
    d["pid"] = d.pop("product_id")
    return scenario(db, **d)


@router.get("/agents/definitions")
def definitions():
    return DEFINITIONS


@router.post("/agents/runs", status_code=202, response_model=QueuedRun)
def run_agents(data: QueryInput, db: Session = DB):
    return enqueue(db, data)


@router.get("/agents/runs")
def runs(db: Session = DB):
    return [
        row_dict(r)
        for r in db.scalars(select(AgentRun).order_by(AgentRun.created_at.desc()).limit(50))
    ]


@router.get("/agents/runs/{identifier}", response_model=RunResponse)
def run_status(identifier: str, db: Session = DB):
    return row_dict(find(db, AgentRun, identifier))


@router.get("/agents/runs/{identifier}/events")
def events(identifier: str, db: Session = DB):
    find(db, AgentRun, identifier)
    return [
        row_dict(e)
        for e in db.scalars(
            select(AgentEvent).where(AgentEvent.run_id == identifier).order_by(AgentEvent.id)
        )
    ]


@router.post("/assistant/sessions", status_code=201)
def new_session(db: Session = DB):
    s = ChatSession(id=str(uuid4()))
    db.add(s)
    db.commit()
    return row_dict(s)


@router.get("/assistant/sessions")
def sessions(db: Session = DB):
    return [
        row_dict(r)
        for r in db.scalars(select(ChatSession).order_by(ChatSession.created_at.desc()).limit(50))
    ]


@router.get("/assistant/sessions/{identifier}/messages")
def messages(identifier: str, db: Session = DB):
    find(db, ChatSession, identifier)
    return [
        row_dict(r)
        for r in db.scalars(
            select(ChatMessage).where(ChatMessage.session_id == identifier).order_by(ChatMessage.id)
        )
    ]


@router.post("/assistant/query", status_code=202, response_model=QueuedRun)
def chat(data: QueryInput, db: Session = DB):
    if not data.session_id:
        raise HTTPException(422, "Create a conversation session first")
    return enqueue(db, data)


@router.get("/reports/{kind}")
def report(kind: str, db: Session = DB):
    if kind == "inventory":
        return inventory_summary(db)
    if kind == "forecasts":
        return forecasts(db)
    if kind == "restocking":
        return recommendations(db)
    raise HTTPException(404, "Report not found")


@router.get("/reports/{kind}/csv")
def export_csv(
    kind: str,
    start: str | None = None,
    end: str | None = None,
    product_id: int | None = None,
    db: Session = DB,
):
    if kind == "inventory":
        rows = inventory_summary(db)["products"]
    elif kind == "forecasts":
        rows = [
            {
                "run_id": r.id,
                "product_id": r.product_id,
                "category_id": r.category_id,
                "model": r.payload["model"],
                **p,
            }
            for r in db.scalars(select(ForecastRun))
            for p in r.payload["forecast"]
        ]
    elif kind == "restocking":
        rows = [
            {
                k: v
                for k, v in {**r.payload, "status": r.status}.items()
                if not isinstance(v, (dict, list))
            }
            for r in db.scalars(select(Recommendation))
        ]
    else:
        raise HTTPException(404, "Report not found")
    if product_id:
        rows = [r for r in rows if r.get("product_id", r.get("id")) == product_id]
    if start:
        rows = [r for r in rows if r.get("date", r.get("as_of", "9999")) >= start]
    if end:
        rows = [r for r in rows if r.get("date", r.get("as_of", "0000")) <= end]
    output = io.StringIO()
    fields = list(dict.fromkeys(k for r in rows for k in r))
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        # Prevent spreadsheet formula execution in untrusted text cells.
        writer.writerow(
            {
                k: (
                    "'" + v
                    if isinstance(v, str) and v.startswith(("=", "+", "-", "@", "\t", "\r"))
                    else v
                )
                for k, v in row.items()
            }
        )
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{kind}.csv"'},
    )
