import { providerLabel } from "../provider";
﻿import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Download, Printer, ShieldCheck } from "lucide-react";
import { api, post, download, money } from "../api";
import { useProducts } from "../hooks";
import { applyTheme } from "../Layout";
import type { Config, Dashboard, Forecast, Recommendation } from "../types";
import {
  Badge,
  Button,
  Empty,
  ErrorBox,
  Loading,
  PageTitle,
  Panel,
  useToast,
} from "../ui";
export function Reports() {
  const [kind, setKind] = useState("inventory");
  const [pid, setPid] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const products = useProducts();
  const toast = useToast();
  const summary = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api<Dashboard>("/dashboard"),
  });
  const forecasts = useQuery({
    queryKey: ["forecasts"],
    queryFn: () => api<Forecast[]>("/forecasts"),
  });
  const plans = useQuery({
    queryKey: ["recommendations"],
    queryFn: () => api<Recommendation[]>("/restocking"),
  });
  return (
    <>
      <PageTitle
        title="Business reports"
        description="Review workspace results and export data for your planning process."
        action={
          <Button onClick={() => window.print()}>
            <Printer size={15} />
            Print report
          </Button>
        }
      />
      <Panel>
        <div className="toolbar">
          <label>
            Report
            <select value={kind} onChange={(e) => setKind(e.target.value)}>
              <option value="inventory">Inventory summary</option>
              <option value="forecasts">Demand forecasts</option>
              <option value="restocking">Restocking drafts</option>
            </select>
          </label>
          <label className="grow">
            Product filter
            <select value={pid} onChange={(e) => setPid(e.target.value)}>
              <option value="">All products</option>
              {products.data?.items.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </label>
          {kind !== "inventory" && (
            <>
              <label>
                From
                <input
                  type="date"
                  value={start}
                  onChange={(e) => setStart(e.target.value)}
                />
              </label>
              <label>
                To
                <input
                  type="date"
                  value={end}
                  onChange={(e) => setEnd(e.target.value)}
                />
              </label>
            </>
          )}
          <Button
            className="primary"
            onClick={() =>
              void download(
                `/reports/${kind}/csv?${new URLSearchParams({ ...(pid ? { product_id: pid } : {}), ...(start && kind !== "inventory" ? { start } : {}), ...(end && kind !== "inventory" ? { end } : {}) })}`,
                `${kind}.csv`,
              ).catch((e) => toast(e.message))
            }
          >
            <Download size={14} />
            Download CSV
          </Button>
        </div>
      </Panel>
      <div style={{ marginTop: 22 }}>
        <ErrorBox error={summary.error ?? forecasts.error ?? plans.error} />
        {summary.isPending ? (
          <Loading />
        ) : kind === "inventory" ? (
          <Panel
            title="Inventory summary"
            subtitle={`Observed records as of ${summary.data?.data_as_of ?? "no sales data"}`}
          >
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Product</th>
                    <th>Stock</th>
                    <th>Unit cost</th>
                    <th>Value</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {summary.data?.products
                    .filter((p) => !pid || p.id === Number(pid))
                    .map((p) => (
                      <tr key={p.id}>
                        <td>{p.name}</td>
                        <td>{p.current_stock}</td>
                        <td>{money(p.unit_cost)}</td>
                        <td>{money(Number(p.unit_cost) * p.current_stock)}</td>
                        <td>{p.status}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </Panel>
        ) : kind === "forecasts" ? (
          <Panel
            title="Demand forecast report"
            subtitle="Predicted values and model evaluation references"
          >
            <table>
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Target</th>
                  <th>Model</th>
                  <th>Forecast units</th>
                  <th>Dates</th>
                </tr>
              </thead>
              <tbody>
                {forecasts.data
                  ?.filter(
                    (f) =>
                      (!pid || f.product_id === Number(pid)) &&
                      (!start || f.forecast.at(-1)!.date >= start) &&
                      (!end || f.forecast[0].date <= end),
                  )
                  .map((f) => (
                    <tr key={f.id}>
                      <td>{f.id.slice(0, 8)}</td>
                      <td>{f.product_id ?? `Category ${f.category_id}`}</td>
                      <td>{f.model}</td>
                      <td>{f.total_demand}</td>
                      <td>
                        {f.forecast[0].date} – {f.forecast.at(-1)?.date}
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </Panel>
        ) : (
          <Panel
            title="Restocking report"
            subtitle="Local recommendations; no external orders"
          >
            <table>
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Recommended</th>
                  <th>Cost</th>
                  <th>Decision</th>
                </tr>
              </thead>
              <tbody>
                {plans.data
                  ?.filter(
                    (r) =>
                      (!pid || r.product_id === Number(pid)) &&
                      (!start || r.as_of >= start) &&
                      (!end || r.as_of <= end),
                  )
                  .map((r) => (
                    <tr key={r.id}>
                      <td>{r.name}</td>
                      <td>{r.recommended_quantity}</td>
                      <td>{money(r.estimated_cost)}</td>
                      <td>{r.status}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </Panel>
        )}
      </div>
      <div style={{ marginTop: 22 }}>
        <Panel
          title="Agent business summaries"
          subtitle="Grounded tool reports from recent workflows"
        >
          <div className="panel-body">
            {summary.data?.recent_runs
              .filter((r) => r.state.final_response)
              .map((r) => (
                <div key={r.id} style={{ marginBottom: 18 }}>
                  <Badge tone={r.mode === "live" ? "green" : "amber"}>
                    {r.mode} · {r.id.slice(0, 8)}
                  </Badge>
                  <p
                    style={{
                      fontSize: 12,
                      whiteSpace: "pre-wrap",
                      marginTop: 8,
                    }}
                  >
                    {r.state.final_response}
                  </p>
                </div>
              ))}
            {!summary.data?.recent_runs.some((r) => r.state.final_response) && (
              <Empty>
                Run an inventory analysis to create a grounded business summary.
              </Empty>
            )}
          </div>
        </Panel>
      </div>
    </>
  );
}
export function Settings() {
  const config = useQuery({
    queryKey: ["config"],
    queryFn: () => api<Config>("/config"),
  });
  const [theme, setTheme] = useState(localStorage.getItem("theme") || "system");
  const [horizon, setHorizon] = useState(
    localStorage.getItem("horizon") || "30",
  );
  const [token, setToken] = useState("");
  const toast = useToast();
  const check = useMutation({
    mutationFn: () =>
      post<{ connected: boolean; message: string }>("/system/llm-check"),
  });
  return (
    <>
      <PageTitle
        title="Workspace settings"
        description="Preferences, service connections, and application information."
      />
      <ErrorBox error={config.error} />
      <Panel title="Preferences" subtitle="Saved in this browser">
        <div className="settings-list">
          <div className="setting-row">
            <div>
              <h3>Appearance</h3>
              <p>Choose light, dark, or your system preference.</p>
            </div>
            <select
              aria-label="Theme preference"
              value={theme}
              onChange={(e) => {
                setTheme(e.target.value);
                applyTheme(e.target.value);
              }}
            >
              <option value="system">System</option>
              <option value="light">Light</option>
              <option value="dark">Dark</option>
            </select>
          </div>
          <div className="setting-row">
            <div>
              <h3>Default forecasting horizon</h3>
              <p>Used when opening Demand forecasting.</p>
            </div>
            <select
              aria-label="Default horizon"
              value={horizon}
              onChange={(e) => {
                setHorizon(e.target.value);
                localStorage.setItem("horizon", e.target.value);
                toast("Default horizon saved");
              }}
            >
              {[7, 14, 30, 60, 90].map((n) => (
                <option key={n} value={n}>
                  {n} days
                </option>
              ))}
            </select>
          </div>
          <div className="setting-row">
            <div>
              <h3>Display currency</h3>
              <p>Fixed to INR for this academic retail workspace.</p>
            </div>
            <Badge>INR · Indian rupee</Badge>
          </div>
        </div>
      </Panel>
      <div style={{ marginTop: 22 }}>
        <Panel
          title="AI & observability"
          subtitle="Credentials are configured only in the backend root .env file"
        >
          <div className="settings-list">
            <div className="setting-row">
              <div>
                <h3>
                  {providerLabel(config.data?.llm_provider)} connection
                </h3>
                <p>
                  {config.data?.llm_model ?? config.data?.gemini_model} ·{" "}
                  {config.data?.llm_provider === "ollama"
                    ? "Local Ollama service; no API key required"
                    : (config.data?.llm_configured ?? config.data?.gemini_configured)
                      ? "API key configured; connectivity not implied"
                      : "API key not configured"}
                </p>
              </div>
              <Button busy={check.isPending} onClick={() => check.mutate()}>
                Test connection
              </Button>
            </div>
            {config.data?.llm_provider === "groq" && (
              <p className="muted" style={{ fontSize: 12 }}>
                Groq requests are paced and capped per workflow. Test connection uses one API request.
                Free-tier quota failures stop live execution; they do not switch to fallback.
              </p>
            )}
            <ErrorBox error={check.error} />
            {check.data && (
              <div className={`notice ${check.data.connected ? "" : "error"}`}>
                {check.data.message}
              </div>
            )}
            <div className="setting-row">
              <div>
                <h3>Agent execution mode</h3>
                <p>Fallback uses deterministic routing and business tools.</p>
              </div>
              <Badge
                tone={config.data?.agent_mode === "live" ? "green" : "amber"}
              >
                {config.data?.agent_mode ?? "Unknown"}
              </Badge>
            </div>
            <div className="setting-row">
              <div>
                <h3>LangSmith tracing</h3>
                <p>
                  Project:{" "}
                  {config.data?.langsmith_project ?? "inventory-assistant"}.
                  Traces can contain user queries and tool data.
                </p>
              </div>
              <Badge
                tone={config.data?.langsmith_tracing ? "green" : "neutral"}
              >
                {config.data?.langsmith_tracing ? "Enabled" : "Disabled"}
              </Badge>
            </div>
            <div className="notice">
              <ShieldCheck size={16} />
              To trace: set LANGSMITH_TRACING=true, LANGSMITH_API_KEY, and
              LANGSMITH_PROJECT in root .env, then restart the backend. US
              endpoint: https://api.smith.langchain.com. Delivery must be
              checked in your LangSmith project.
            </div>
          </div>
        </Panel>
      </div>
      <div style={{ marginTop: 22 }}>
        <Panel
          title="Application information"
          subtitle="Inventory Assistant · Multi-Agent Intelligent Inventory & Demand Planning"
        >
          <div className="settings-list">
            <div className="setting-row">
              <div>
                <h3>Synthetic demonstration data</h3>
                <p>{config.data?.synthetic_dataset}</p>
              </div>
              <Badge>Seed 42</Badge>
            </div>
            <div className="setting-row">
              <div>
                <h3>Restricted deployment access</h3>
                <p>
                  Paste your deployment access token here only when using a
                  protected backend. It stays in this tab’s session storage.
                </p>
              </div>
              <div style={{ maxWidth: 250 }}>
                <input
                  type="password"
                  aria-label="Deployment access token"
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  autoComplete="off"
                />
                <Button
                  style={{ marginTop: 8 }}
                  onClick={() => {
                    if (token) sessionStorage.setItem("accessToken", token);
                    else sessionStorage.removeItem("accessToken");
                    setToken("");
                    void config.refetch();
                    toast("Tab access configuration updated");
                  }}
                >
                  Save tab access
                </Button>
              </div>
            </div>
            <p className="muted" style={{ fontSize: 11, marginTop: 15 }}>
              Version 0.1.0 · FastAPI / React / LangGraph · Approval saves local
              drafts. Forecasting estimates observed sales, which may understate
              unmet demand.
            </p>
          </div>
        </Panel>
      </div>
    </>
  );
}
