"""LangChain typed tool closures over one run's database session and scope."""

from langchain_core.tools import tool
from sqlalchemy import func, select

from backend.app.models.entities import ImportRecord, Product, Sale
from backend.app.services.forecasting import generate_forecast
from backend.app.services.inventory import inventory_summary, product_dict, require_product
from backend.app.services.restocking import create_recommendation, scenario


def make_tools(db, state):
    def scope():
        if state.get("product_id"):
            return [state["product_id"]]
        ids = list(
            db.scalars(
                select(Product.id)
                .where(Product.archived.is_(False))
                .order_by(Product.current_stock, Product.id)
                .limit(5)
            )
        )
        if not ids:
            raise ValueError("Load inventory data first")
        note = "Broad forecast/restocking scope is limited to the five lowest-stock active products; choose a product for a focused run."
        if note not in state["warnings"]:
            state["warnings"].append(note)
        return ids

    @tool
    def get_inventory_summary() -> dict:
        """Read inventory value, coverage, movement and risks from real database records."""
        return inventory_summary(db)

    @tool
    def get_low_stock_products() -> dict:
        """Return low-stock and out-of-stock products with calculated coverage."""
        s = inventory_summary(db)
        return {**s, "products": [p for p in s["products"] if p["status"] != "healthy"]}

    @tool
    def get_product_details() -> dict:
        """Read the explicitly selected product, or inventory summary when unspecified."""
        if not state.get("product_id"):
            return inventory_summary(db)
        return product_dict(require_product(db, state["product_id"]))

    @tool
    def forecast_demand() -> dict:
        """Calculate forecasts and real validation metrics for the run's product scope and horizon."""
        return {
            "forecasts": [
                generate_forecast(db, product_id=pid, horizon=state["horizon"]) for pid in scope()
            ]
        }

    @tool
    def calculate_restocking() -> dict:
        """Calculate purchasing recommendations requiring explicit subsequent human approval."""
        return {
            "recommendations": [
                create_recommendation(db, pid, state["horizon"]) for pid in scope()
            ],
            "approval_status": "pending",
        }

    @tool
    def simulate_scenario() -> dict:
        """Run a clearly labelled demand-percentage simulation without creating purchase drafts."""
        import re

        match = re.search(r"(-?\d+(?:\.\d+)?)\s*%", state["user_query"])
        change = float(match.group(1)) if match else 20
        if not -100 <= change <= 500:
            raise ValueError("Demand change must be between -100 and 500 percent")
        return {
            "simulations": [
                dict(product_id=pid, **scenario(db, pid, state["horizon"], change))
                for pid in scope()
            ]
        }

    @tool
    def inspect_dataset() -> dict:
        """Inspect persisted sales/product relationships, completeness and missing daily observations."""
        total = db.scalar(select(func.count()).select_from(Sale))
        bounds = list(
            db.execute(
                select(
                    Sale.product_id,
                    func.min(Sale.sale_date),
                    func.max(Sale.sale_date),
                    func.count(),
                ).group_by(Sale.product_id)
            )
        )
        gaps = [
            {"product_id": p, "missing_days": (end - start).days + 1 - count}
            for p, start, end, count in bounds
            if (end - start).days + 1 != count
        ]
        return {
            "products": db.scalar(select(func.count()).select_from(Product)),
            "sales_rows": total,
            "missing_date_products": gaps,
            "constraints": "Unique product/day, nonnegative values and foreign keys enforced.",
            "missing_date_policy": "Never silently fill gaps with zero.",
            "import_policy": "Validate uploaded CSV before explicit confirmation.",
        }

    @tool
    def inspect_imports() -> dict:
        """Read validation summaries of the ten latest uploaded import previews."""
        return {
            "imports": [
                {
                    "id": r.id,
                    "status": r.status,
                    "kind": r.kind,
                    "row_count": r.payload["row_count"],
                    "errors": r.payload["errors"],
                }
                for r in db.scalars(
                    select(ImportRecord).order_by(ImportRecord.created_at.desc()).limit(10)
                )
            ]
        }

    @tool
    def build_business_report() -> dict:
        """Summarize only completed, referenced numerical tool outputs; do not invent business facts."""
        results = state.get("tool_results", {})
        summary = []
        refs = []
        for name, output in results.items():
            if name.startswith("get_") and "total_products" in output:
                summary.append(
                    f"Observed: {output['total_products']} active products; {output['low_stock']} low-stock; {output['out_of_stock']} out-of-stock. Inventory value INR {output['inventory_value']}."
                )
            if name == "get_product_details" and "sku" in output:
                summary.append(
                    f"Observed product #{output['id']} ({output['name']}): stock {output['current_stock']}, minimum {output['minimum_stock']}, cost INR {output['unit_cost']}."
                )
            if "simulations" in output:
                for sim in output["simulations"]:
                    summary.append(
                        f"Simulation: product #{sim['product_id']}, adjusted recommended quantity {sim['adjusted']['recommended_quantity']}, cost difference INR {sim['cost_difference']}. Inventory unchanged."
                    )
            if "forecasts" in output:
                for f in output["forecasts"]:
                    summary.append(
                        f"Forecast: product #{f['product_id']}, {f['horizon']} days, {f['total_demand']} units, selected {f['model']}."
                    )
                    refs.append(f["id"])
            if "recommendations" in output:
                for r in output["recommendations"]:
                    summary.append(
                        f"Calculated draft: product #{r['product_id']}, {r['recommended_quantity']} units, INR {r['estimated_cost']}; approval {r['status']}."
                    )
                    refs.append(r["id"])
            if "sales_rows" in output:
                summary.append(
                    f"Validated database: {output['sales_rows']} sales rows; {len(output['missing_date_products'])} products with date gaps."
                )
        if not summary:
            summary = [
                "Results are available in the structured tool output. No additional numerical conclusions were generated."
            ]
        return {
            "summary": "\n".join(summary),
            "references": refs,
            "source": "Deterministic report built from approved tool outputs",
            "assumptions": state["warnings"],
        }

    return {
        t.name: t
        for t in [
            get_inventory_summary,
            get_low_stock_products,
            get_product_details,
            forecast_demand,
            calculate_restocking,
            simulate_scenario,
            inspect_dataset,
            inspect_imports,
            build_business_report,
        ]
    }
