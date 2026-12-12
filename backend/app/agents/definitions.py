"""Six primary roles; tools are isolated by specialist allowlist."""

DEFINITIONS = {
    "supervisor": {
        "role": "Supervisor Agent",
        "objective": "Plan, delegate, validate dependencies and determine completion.",
        "tools": [],
    },
    "data": {
        "role": "Data Processing Agent",
        "objective": "Inspect completeness, date gaps, duplicates, missing values and import previews.",
        "tools": ["inspect_dataset", "inspect_imports"],
    },
    "inventory": {
        "role": "Inventory Analysis Agent",
        "objective": "Analyze stock, value, coverage, movement and stockout risks using persisted records.",
        "tools": ["get_inventory_summary", "get_low_stock_products", "get_product_details"],
    },
    "forecasting": {
        "role": "Demand Forecasting Agent",
        "objective": "Evaluate eligible numerical models chronologically and forecast observed sales.",
        "tools": ["forecast_demand"],
    },
    "restocking": {
        "role": "Restocking and Optimization Agent",
        "objective": "Consume inventory and forecasts, calculate protection-period targets, propose local drafts for human review.",
        "tools": ["calculate_restocking", "simulate_scenario"],
    },
    "insights": {
        "role": "Insights and Reporting Agent",
        "objective": "Assemble referenced, grounded business findings from completed tool outputs.",
        "tools": ["build_business_report"],
    },
}
