import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import { Download, ChartNoAxesCombined } from "lucide-react";
import { api, post, download, number } from "../api";
import { useProducts, useCatalog } from "../hooks";
import type { Forecast } from "../types";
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
import { ForecastChart } from "../charts";
export function ForecastResult({ forecast }: { forecast: Forecast }) {
  return (
    <>
      <Panel
        title="Demand projection"
        subtitle="Observed sales and numerical multi-step forecast"
        action={
          <Badge tone="green">{forecast.model.replaceAll("_", " ")}</Badge>
        }
      >
        <ForecastChart data={forecast} />
      </Panel>
      <div className="grid-2 equal" style={{ marginTop: 22 }}>
        <Panel
          title="Model comparison"
          subtitle={`Validation: ${forecast.validation_days} chronological days · lower error is better`}
        >
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Model</th>
                  <th>MAE</th>
                  <th>RMSE</th>
                  <th>WAPE</th>
                </tr>
              </thead>
              <tbody>
                {forecast.model_comparison.map((m) => (
                  <tr key={m.model}>
                    <td>
                      {m.model.replaceAll("_", " ")}{" "}
                      {m.model === forecast.model && (
                        <Badge tone="green">Selected</Badge>
                      )}
                    </td>
                    <td>{m.mae}</td>
                    <td>{m.rmse}</td>
                    <td>
                      {m.wape === null
                        ? "Undefined"
                        : `${(m.wape * 100).toFixed(1)}%`}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="panel-body" style={{ paddingTop: 15 }}>
            <p className="muted" style={{ fontSize: 11 }}>
              {forecast.test_metrics
                ? `Separate test (${forecast.test_days} days): MAE ${forecast.test_metrics.mae} · RMSE ${forecast.test_metrics.rmse}`
                : "No separate test block: insufficient history. Validation used only for selection."}
            </p>
          </div>
        </Panel>
        <Panel
          title="Planning context"
          subtitle="Forecasts are estimates, not guaranteed demand"
        >
          <div className="panel-body">
            <div className="scenario-value">
              {number(forecast.total_demand)} <small>predicted units</small>
            </div>
            <p className="muted" style={{ fontSize: 11, marginBottom: 12 }}>
              {forecast.horizon}-day horizon · reference{" "}
              {forecast.id.slice(0, 8)}
            </p>
            {[...forecast.warnings, ...forecast.limitations].map((w, i) => (
              <p
                key={i}
                className="muted"
                style={{ fontSize: 10, marginTop: 6 }}
              >
                • {w}
              </p>
            ))}
          </div>
        </Panel>
      </div>
    </>
  );
}
export default function Forecasting() {
  const products = useProducts();
  const catalog = useCatalog();
  const [target, setTarget] = useState("product");
  const [pid, setPid] = useState("");
  const [cid, setCid] = useState("");
  const [horizon, setHorizon] = useState(
    Number(localStorage.getItem("horizon") || 30),
  );
  const [result, setResult] = useState<Forecast | null>(null);
  const [params] = useSearchParams();
  const toast = useToast();
  const selected = useQuery({
    queryKey: ["forecast", params.get("forecast")],
    queryFn: () => api<Forecast>(`/forecasts/${params.get("forecast")}`),
    enabled: !!params.get("forecast"),
  });
  const history = useQuery({
    queryKey: ["forecasts"],
    queryFn: () => api<Forecast[]>("/forecasts"),
  });
  const generate = useMutation({
    mutationFn: () =>
      post<Forecast>("/forecasts", {
        [target === "product" ? "product_id" : "category_id"]: Number(
          target === "product" ? pid : cid,
        ),
        horizon,
      }),
    onSuccess: (r) => {
      setResult(r);
      void history.refetch();
      toast("Forecast evaluated and saved");
    },
  });
  const f = result ?? selected.data;
  return (
    <>
      <PageTitle
        title="Demand forecasting"
        description="Compare three models. Plan with real validation metrics."
        action={
          <Button
            onClick={() =>
              void download("/reports/forecasts/csv", "forecasts.csv").catch(
                (e) => toast(e.message),
              )
            }
          >
            <Download size={14} />
            Export forecasts
          </Button>
        }
      />
      <Panel>
        <div className="toolbar">
          <label>
            Forecast level
            <select value={target} onChange={(e) => setTarget(e.target.value)}>
              <option value="product">Product</option>
              <option value="category">Category</option>
            </select>
          </label>
          {target === "product" ? (
            <label className="grow">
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
          ) : (
            <label className="grow">
              Category
              <select value={cid} onChange={(e) => setCid(e.target.value)}>
                <option value="">Choose a category</option>
                {catalog.data?.categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </label>
          )}
          <label>
            Horizon
            <select
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
            >
              {[7, 14, 30, 60, 90].map((h) => (
                <option key={h} value={h}>
                  {h} days
                </option>
              ))}
            </select>
          </label>
          <Button
            className="primary"
            disabled={!(target === "product" ? pid : cid)}
            busy={generate.isPending}
            onClick={() => generate.mutate()}
          >
            <ChartNoAxesCombined size={15} />
            Generate forecast
          </Button>
        </div>
      </Panel>
      <div style={{ marginTop: 22 }}>
        <ErrorBox
          error={
            generate.error ?? selected.error ?? products.error ?? catalog.error
          }
        />
        {generate.isPending ? (
          <Loading />
        ) : f ? (
          <ForecastResult forecast={f} />
        ) : (
          <Panel>
            <Empty>
              Select a product or category, then generate an evaluated forecast.
            </Empty>
          </Panel>
        )}
      </div>
      <Panel
        title="Forecast history"
        subtitle="Saved model evaluations and prediction runs"
      >
        <ErrorBox error={history.error} />
        {history.isPending ? (
          <Loading />
        ) : history.data?.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Target</th>
                  <th>Horizon</th>
                  <th>Model</th>
                  <th>Total demand</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {history.data.map((r) => (
                  <tr key={r.id}>
                    <td>{r.id.slice(0, 8)}</td>
                    <td>
                      {r.product_id
                        ? (products.data?.items.find(
                            (p) => p.id === r.product_id,
                          )?.name ?? `Product #${r.product_id}`)
                        : `Category #${r.category_id}`}
                    </td>
                    <td>{r.horizon} days</td>
                    <td>{r.model.replaceAll("_", " ")}</td>
                    <td>{number(r.total_demand)}</td>
                    <td>
                      <button
                        onClick={() => {
                          setResult(r);
                          window.scrollTo({ top: 0, behavior: "smooth" });
                        }}
                      >
                        View forecast
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty>No forecast runs saved yet.</Empty>
        )}
      </Panel>
    </>
  );
}
