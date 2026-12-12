import { useQuery } from "@tanstack/react-query";
import { useNavigate, Link } from "react-router-dom";
import {
  Package,
  Wallet,
  TriangleAlert,
  PackageX,
  Workflow,
  ArrowUpRight,
  Play,
  Sparkles,
} from "lucide-react";
import { api, money, number } from "../api";
import { useStartRun } from "../hooks";
import type { Dashboard } from "../types";
import {
  Badge,
  Button,
  Empty,
  ErrorBox,
  Loading,
  PageTitle,
  Panel,
} from "../ui";
import { SalesChart } from "../charts";
export default function Overview() {
  const query = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api<Dashboard>("/dashboard"),
  });
  const start = useStartRun();
  const navigate = useNavigate();
  const data = query.data;
  return (
    <>
      <PageTitle
        title="Inventory overview"
        description="A clear picture of your stock, demand, and next best actions."
        action={
          <Button
            className="primary"
            busy={start.isPending}
            onClick={() =>
              start.mutate(
                {
                  query:
                    "Analyze inventory stockout risks and low stock products",
                },
                { onSuccess: (r) => navigate(`/agents?run=${r.id}`) },
              )
            }
          >
            <Play size={14} />
            Run Inventory Analysis
          </Button>
        }
      />
      <ErrorBox error={query.error} retry={() => void query.refetch()} />
      <ErrorBox error={start.error} />
      {query.isPending ? (
        <Loading />
      ) : (
        data && (
          <>
            <div className="intro-strip">
              <Sparkles size={18} />
              <div>
                <strong>Smarter decisions start with your data.</strong>
                <small>
                  Six specialized agents. Numerical forecasting. You stay in
                  control.
                </small>
              </div>
              <Badge tone="purple">Human oversight</Badge>
            </div>
            <div className="metrics">
              {[
                {
                  label: "Total products",
                  value: number(data.total_products),
                  note: "Across 6 retail categories",
                  icon: Package,
                  tone: "purple",
                },
                {
                  label: "Inventory value",
                  value: money(data.inventory_value),
                  note: "At recorded unit cost",
                  icon: Wallet,
                  tone: "green",
                },
                {
                  label: "Low-stock products",
                  value: data.low_stock,
                  note: "At or below minimum stock",
                  icon: TriangleAlert,
                  tone: "amber",
                },
                {
                  label: "Out of stock",
                  value: data.out_of_stock,
                  note: `${data.at_risk} products at stockout risk`,
                  icon: PackageX,
                  tone: "red",
                },
              ].map((m) => (
                <div className="panel metric" key={m.label}>
                  <div className="metric-top">
                    {m.label}
                    <span className="metric-icon">
                      <m.icon size={17} />
                    </span>
                  </div>
                  <div className="metric-value">{m.value}</div>
                  <div className="metric-note">{m.note}</div>
                </div>
              ))}
            </div>
            <div className="grid-2">
              <Panel
                title="Sales performance"
                subtitle="Observed daily unit sales · last 60 recorded days"
                action={<Badge>Daily sales</Badge>}
              >
                {data.sales_trends.length ? (
                  <SalesChart data={data.sales_trends} />
                ) : (
                  <Empty>
                    Load the demonstration dataset from Data management.
                  </Empty>
                )}
              </Panel>
              <Panel
                title="Inventory by category"
                subtitle="Share of products in the workspace"
              >
                <div className="category-list">
                  {data.categories.map((c, i) => (
                    <div key={c.name} style={{ marginBottom: 8 }}>
                      <div className="category-row">
                        <span>
                          <i
                            className="legend-dot"
                            style={{
                              background: [
                                "#6366f1",
                                "#14b8a6",
                                "#f59e0b",
                                "#8b5cf6",
                                "#0ea5e9",
                                "#94a3b8",
                              ][i],
                            }}
                          />
                          {c.name}
                        </span>
                        <small>{c.products} products</small>
                      </div>
                      <div
                        style={{
                          height: 5,
                          background: "var(--surface2)",
                          borderRadius: 4,
                        }}
                      >
                        <div
                          style={{
                            height: "100%",
                            width: `${(c.products / Math.max(1, data.total_products)) * 100}%`,
                            background: [
                              "#6366f1",
                              "#14b8a6",
                              "#f59e0b",
                              "#8b5cf6",
                              "#0ea5e9",
                              "#94a3b8",
                            ][i],
                            borderRadius: 4,
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
                <div className="panel-body muted" style={{ fontSize: 10 }}>
                  Data as of {data.data_as_of ?? "no sales yet"} ·{" "}
                  {data.synthetic
                    ? "Synthetic demo dataset"
                    : "Workspace records"}
                </div>
              </Panel>
            </div>
            <div className="grid-2">
              <Panel
                title="Products that need attention"
                subtitle="Low stock and immediate coverage risks"
                action={
                  <Link
                    to="/alerts"
                    className="inline-actions"
                    style={{ fontSize: 11 }}
                  >
                    View alerts
                    <ArrowUpRight size={13} />
                  </Link>
                }
              >
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Product</th>
                        <th>On hand</th>
                        <th>Coverage</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.products
                        .filter(
                          (p) => p.status !== "healthy" || p.stockout_risk,
                        )
                        .slice(0, 6)
                        .map((p) => (
                          <tr key={p.id}>
                            <td>
                              <strong>{p.name}</strong>
                              <small>{p.sku}</small>
                            </td>
                            <td>{p.current_stock} units</td>
                            <td>{p.coverage_days ?? "—"} days</td>
                            <td>
                              <Badge
                                tone={p.status === "out" ? "red" : "amber"}
                              >
                                {p.status === "out"
                                  ? "Out of stock"
                                  : p.stockout_risk
                                    ? "At risk"
                                    : "Low stock"}
                              </Badge>
                            </td>
                          </tr>
                        ))}
                    </tbody>
                  </table>
                </div>
                {!data.products.length && (
                  <Empty>Your product workspace is empty.</Empty>
                )}
              </Panel>
              <Panel
                title="Agent activity"
                subtitle="Your most recent inventory workflows"
                action={
                  <Link to="/agents">
                    <ArrowUpRight size={16} />
                  </Link>
                }
              >
                <div className="mini-list">
                  {data.recent_runs.length ? (
                    data.recent_runs.slice(0, 4).map((r) => (
                      <Link
                        to={`/agents?run=${r.id}`}
                        key={r.id}
                        className="mini-row"
                      >
                        <span className="agent-avatar">
                          <Workflow size={16} />
                        </span>
                        <div>
                          <p style={{ color: "var(--text)" }}>
                            {r.query.slice(0, 45)}
                          </p>
                          <small>
                            {r.state.completed_agents?.join(" → ") || "Queued"}
                          </small>
                        </div>
                        <Badge tone={r.status === "failed" ? "red" : "green"}>
                          {r.status.replaceAll("_", " ")}
                        </Badge>
                      </Link>
                    ))
                  ) : (
                    <Empty>
                      Run your first inventory analysis to see the agents at
                      work.
                    </Empty>
                  )}
                </div>
              </Panel>
            </div>
            <div className="grid-2 equal">
              <Panel
                title="Recent forecasts"
                subtitle="Evaluated predictions from numerical models"
              >
                <div className="mini-list">
                  {data.recent_forecasts.map((f) => (
                    <Link
                      className="mini-row"
                      to={`/forecasting?forecast=${f.id}`}
                      key={f.id}
                    >
                      <div>
                        <p>
                          Product #{f.product_id ?? `category ${f.category_id}`}
                        </p>
                        <small>
                          {f.model.replaceAll("_", " ")} · {f.horizon} days
                        </small>
                      </div>
                      <Badge tone="purple">
                        {number(f.total_demand)} units
                      </Badge>
                    </Link>
                  ))}
                  {!data.recent_forecasts.length && (
                    <Empty>
                      No forecasts yet. Generate one in Demand forecasting.
                    </Empty>
                  )}
                </div>
              </Panel>
              <Panel
                title="Purchase review"
                subtitle="Recommendations remain local drafts"
              >
                <div className="mini-list">
                  {data.recent_recommendations.map((r) => (
                    <Link className="mini-row" to="/restocking" key={r.id}>
                      <div>
                        <p>{r.name}</p>
                        <small>
                          {r.recommended_quantity} units ·{" "}
                          {money(r.estimated_cost)}
                        </small>
                      </div>
                      <Badge tone={r.status === "pending" ? "amber" : "green"}>
                        {r.status}
                      </Badge>
                    </Link>
                  ))}
                  {!data.recent_recommendations.length && (
                    <Empty>
                      Prepare a restocking plan to review purchasing drafts.
                    </Empty>
                  )}
                </div>
              </Panel>
            </div>
          </>
        )
      )}
    </>
  );
}
