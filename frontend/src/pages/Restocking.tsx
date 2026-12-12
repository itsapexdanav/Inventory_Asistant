import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ShoppingCart, ShieldCheck, Download } from "lucide-react";
import { api, post, money, download } from "../api";
import { useProducts } from "../hooks";
import type { Recommendation } from "../types";
import {
  Badge,
  Button,
  Empty,
  ErrorBox,
  Loading,
  Modal,
  PageTitle,
  Panel,
  useToast,
} from "../ui";
export default function Restocking() {
  const products = useProducts();
  const [pid, setPid] = useState("");
  const [horizon, setHorizon] = useState(30);
  const [review, setReview] = useState<Recommendation | null>(null);
  const [decision, setDecision] = useState("approved");
  const toast = useToast();
  const cache = useQueryClient();
  const query = useQuery({
    queryKey: ["recommendations"],
    queryFn: () => api<Recommendation[]>("/restocking"),
  });
  const create = useMutation({
    mutationFn: () =>
      post<Recommendation>("/restocking", { product_id: Number(pid), horizon }),
    onSuccess: (r) => {
      setReview(r);
      void cache.invalidateQueries();
      toast("Calculated draft ready for human review");
    },
  });
  const decide = useMutation({
    mutationFn: () =>
      post(`/restocking/${review?.id}/decision`, { decision, confirm: true }),
    onSuccess: () => {
      setReview(null);
      void cache.invalidateQueries();
      toast(
        decision === "approved"
          ? "Local draft approved; no purchase placed"
          : "Draft rejected",
      );
    },
  });
  return (
    <>
      <PageTitle
        title="Restocking & optimization"
        description="Turn demand forecasts into purchasing drafts you can review."
        action={
          <Button
            onClick={() =>
              void download("/reports/restocking/csv", "restocking.csv").catch(
                (e) => toast(e.message),
              )
            }
          >
            <Download size={14} />
            Export recommendations
          </Button>
        }
      />
      <div className="notice">
        <ShieldCheck size={18} />
        Recommendations require human approval. Approvals save local drafts; no
        supplier orders are placed.
      </div>
      <Panel>
        <div className="toolbar">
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
          <label>
            Review period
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
          <Button
            className="primary"
            disabled={!pid}
            busy={create.isPending}
            onClick={() => create.mutate()}
          >
            <ShoppingCart size={15} />
            Calculate recommendation
          </Button>
        </div>
      </Panel>
      <div style={{ marginTop: 22 }}>
        <ErrorBox error={create.error ?? query.error ?? products.error} />
        <Panel
          title="Purchase recommendations"
          subtitle="Protection period = supplier lead time + review period"
        >
          {query.isPending ? (
            <Loading />
          ) : query.data?.length ? (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Product</th>
                    <th>Stock / demand</th>
                    <th>Reorder point</th>
                    <th>Order qty.</th>
                    <th>Cost</th>
                    <th>Priority</th>
                    <th>Status</th>
                    <th>Review</th>
                  </tr>
                </thead>
                <tbody>
                  {query.data.map((r) => (
                    <tr key={r.id}>
                      <td>
                        <strong>{r.name}</strong>
                        <small>Lead time {r.lead_time} days</small>
                      </td>
                      <td>
                        {r.current_stock} / {r.forecast_demand.toFixed(0)}
                        <small>Safety stock {r.safety_stock}</small>
                      </td>
                      <td>{r.reorder_point}</td>
                      <td>{r.recommended_quantity}</td>
                      <td>{money(r.estimated_cost)}</td>
                      <td>
                        <Badge
                          tone={
                            r.priority === "urgent"
                              ? "red"
                              : r.priority === "review"
                                ? "amber"
                                : "green"
                          }
                        >
                          {r.priority}
                        </Badge>
                      </td>
                      <td>
                        <Badge
                          tone={
                            r.status === "pending"
                              ? "amber"
                              : r.status === "approved"
                                ? "green"
                                : "red"
                          }
                        >
                          {r.status}
                        </Badge>
                      </td>
                      <td>
                        <button
                          onClick={() => {
                            setReview(r);
                            decide.reset();
                          }}
                        >
                          View draft
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <Empty>
              Choose a product to calculate its first purchasing recommendation.
            </Empty>
          )}
        </Panel>
      </div>
      <Modal
        open={!!review}
        onOpenChange={() => setReview(null)}
        title={`Review draft · ${review?.name ?? ""}`}
      >
        {review && (
          <>
            <div className="form-grid">
              {[
                [
                  "Recommended quantity",
                  `${review.recommended_quantity} units`,
                ],
                ["Estimated cost", money(review.estimated_cost)],
                ["Reorder point", review.reorder_point],
                ["Target inventory", review.target_inventory],
                [
                  "Coverage",
                  review.coverage_days === null
                    ? "No expected demand"
                    : `${review.coverage_days} days`,
                ],
                ["Estimated stockout", review.stockout_date ?? "Not estimated"],
              ].map(([label, value]) => (
                <div key={label} className="panel metric">
                  <small>{label}</small>
                  <h3 style={{ marginTop: 7 }}>{value}</h3>
                </div>
              ))}
            </div>
            {review.expedite && (
              <div className="notice error">
                Stock may run out before supplier delivery. Review expedited
                delivery.
              </div>
            )}
            <p className="muted" style={{ fontSize: 11 }}>
              As of {review.as_of}. {review.assumptions.join(" ")}
            </p>
            <p className="muted" style={{ fontSize: 10, margin: "10px 0" }}>
              Forecast reference: {review.forecast_id}
            </p>
            {review.status === "pending" ? (
              <>
                <label>
                  Human decision
                  <select
                    value={decision}
                    onChange={(e) => setDecision(e.target.value)}
                  >
                    <option value="approved">Approve local draft</option>
                    <option value="rejected">Reject draft</option>
                  </select>
                </label>
                <ErrorBox error={decide.error} />
                <Button
                  className="primary"
                  style={{ marginTop: 16 }}
                  busy={decide.isPending}
                  onClick={() => decide.mutate()}
                >
                  Confirm {decision === "approved" ? "approval" : "rejection"}
                </Button>
              </>
            ) : (
              <Badge tone="green">Reviewed: {review.status}</Badge>
            )}
          </>
        )}
      </Modal>
    </>
  );
}
