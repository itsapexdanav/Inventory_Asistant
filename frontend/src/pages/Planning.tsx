import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { SlidersHorizontal } from "lucide-react";
import { api, post, money } from "../api";
import { useProducts } from "../hooks";
import type { Dashboard, Recommendation } from "../types";
import {
  Badge,
  Button,
  Empty,
  ErrorBox,
  Loading,
  PageTitle,
  Panel,
} from "../ui";
export function Alerts() {
  const query = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api<Dashboard>("/dashboard"),
  });
  const [filter, setFilter] = useState("risk");
  const rows =
    query.data?.products.filter((p) =>
      filter === "risk"
        ? p.stockout_risk
        : filter === "overstock"
          ? p.overstock
          : filter === "slow"
            ? (p.daily_sales ?? 0) < 2
            : p.status === filter,
    ) ?? [];
  return (
    <>
      <PageTitle
        title="Alerts & risks"
        description="Prioritize inventory issues using recorded stock and recent sales."
      />
      <Panel>
        <div className="toolbar">
          <label>
            Alert type
            <select value={filter} onChange={(e) => setFilter(e.target.value)}>
              <option value="risk">Stockout risk</option>
              <option value="low">Low stock</option>
              <option value="out">Out of stock</option>
              <option value="overstock">
                Potential overstock (&gt;90 days)
              </option>
              <option value="slow">Slow movement (&lt;2 units/day)</option>
            </select>
          </label>
        </div>
        <ErrorBox error={query.error} />
        {query.isPending ? (
          <Loading />
        ) : rows.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Stock</th>
                  <th>Daily sales</th>
                  <th>Coverage</th>
                  <th>Lead time</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <strong>{p.name}</strong>
                      <small>{p.sku}</small>
                    </td>
                    <td>{p.current_stock}</td>
                    <td>{p.daily_sales}</td>
                    <td>{p.coverage_days ?? "No sales"} days</td>
                    <td>{p.supplier_lead_time_days} days</td>
                    <td>
                      <Link to="/restocking">Review restocking →</Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty>No products match this alert type.</Empty>
        )}
        <div className="panel-body" style={{ paddingTop: 18 }}>
          <p className="muted" style={{ fontSize: 11 }}>
            Coverage = on-hand / trailing 30-day average observed sales, as of{" "}
            {query.data?.data_as_of ?? "no data"}. A risk means coverage is
            shorter than supplier lead time.
          </p>
        </div>
      </Panel>
    </>
  );
}
type Simulation = {
  simulation: boolean;
  original: Recommendation;
  adjusted: Recommendation;
  cost_difference: string;
  inventory_modified: boolean;
};
export function Scenarios() {
  const products = useProducts();
  const [pid, setPid] = useState("");
  const [change, setChange] = useState(20);
  const [lead, setLead] = useState("");
  const [safety, setSafety] = useState("");
  const [horizon, setHorizon] = useState(30);
  const simulate = useMutation({
    mutationFn: () =>
      post<Simulation>("/scenarios", {
        product_id: Number(pid),
        horizon,
        demand_change: change,
        lead_time: lead === "" ? null : Number(lead),
        safety_stock: safety === "" ? null : Number(safety),
      }),
  });
  const result = simulate.data;
  return (
    <>
      <PageTitle
        title="What-if scenarios"
        description="Explore demand and supply changes before making a decision."
        action={<Badge tone="purple">Simulation · Inventory unchanged</Badge>}
      />
      <div className="grid-2">
        <Panel
          title="Scenario inputs"
          subtitle="Compare an adjusted projection against the current baseline"
        >
          <div className="panel-body">
            <label>
              Product
              <select value={pid} onChange={(e) => setPid(e.target.value)}>
                <option value="">Choose a product</option>
                {products.data?.items.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </label>
            <div className="form-grid">
              <label className="full">
                Demand change: {change > 0 ? "+" : ""}
                {change}%
                <input
                  type="range"
                  min="-100"
                  max="200"
                  step="5"
                  value={change}
                  onChange={(e) => setChange(Number(e.target.value))}
                />
              </label>
              <label>
                Lead time (days)
                <input
                  type="number"
                  min="0"
                  max="365"
                  placeholder="Use product setting"
                  value={lead}
                  onChange={(e) => setLead(e.target.value)}
                />
              </label>
              <label>
                Safety stock (units)
                <input
                  type="number"
                  min="0"
                  placeholder="Use product setting"
                  value={safety}
                  onChange={(e) => setSafety(e.target.value)}
                />
              </label>
              <label>
                Planning horizon
                <select
                  value={horizon}
                  onChange={(e) => setHorizon(Number(e.target.value))}
                >
                  {[7, 14, 30, 60, 90].map((n) => (
                    <option key={n} value={n}>
                      {n} days
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <ErrorBox error={simulate.error ?? products.error} />
            <Button
              className="primary"
              disabled={!pid}
              busy={simulate.isPending}
              onClick={() => simulate.mutate()}
            >
              <SlidersHorizontal size={15} />
              Run simulation
            </Button>
          </div>
        </Panel>
        <Panel
          title="Cost impact"
          subtitle="Calculated change in recommended purchasing"
        >
          <div className="panel-body">
            {result ? (
              <>
                <div className="scenario-value">
                  {money(result.cost_difference)}
                </div>
                <p className="muted" style={{ fontSize: 12 }}>
                  Estimated cost difference
                </p>
                <div className="notice" style={{ marginTop: 25 }}>
                  No stock movements or purchase drafts were created by this
                  simulation. Forecast evaluations may be cached locally.
                </div>
              </>
            ) : (
              <Empty>
                Run a simulation to compare purchasing costs and stockout risk.
              </Empty>
            )}
          </div>
        </Panel>
      </div>
      {result && (
        <Panel
          title="Baseline vs. adjusted"
          subtitle="Calculated using the same protection-period formulas"
        >
          <table>
            <thead>
              <tr>
                <th>Measure</th>
                <th>Original</th>
                <th>Adjusted simulation</th>
              </tr>
            </thead>
            <tbody>
              {(
                [
                  { key: "daily_demand", label: "Daily forecast units" },
                  { key: "reorder_point", label: "Reorder point" },
                  {
                    key: "recommended_quantity",
                    label: "Recommended quantity",
                  },
                  { key: "estimated_cost", label: "Estimated cost (INR)" },
                  { key: "coverage_days", label: "Stock coverage (days)" },
                  { key: "priority", label: "Stockout risk / priority" },
                ] as const
              ).map((f) => (
                <tr key={f.key}>
                  <td>{f.label}</td>
                  <td>{result.original[f.key] ?? "No demand"}</td>
                  <td>{result.adjusted[f.key] ?? "No demand"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      )}
    </>
  );
}
