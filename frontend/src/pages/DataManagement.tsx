import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Upload, Download, Database, ShieldCheck } from "lucide-react";
import { api, post, download } from "../api";
import { useStartRun, useRun } from "../hooks";
import type { ImportPreview, ImportHistory } from "../types";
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
export default function DataManagement() {
  const [kind, setKind] = useState("inventory");
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [seedOpen, setSeedOpen] = useState(false);
  const [runId, setRunId] = useState("");
  const run = useRun(runId);
  const start = useStartRun();
  const cache = useQueryClient();
  const toast = useToast();
  const history = useQuery({
    queryKey: ["imports"],
    queryFn: () => api<ImportHistory[]>("/data/imports"),
  });
  const upload = useMutation({
    mutationFn: (file: File) => {
      if (file.size > 5 * 1024 * 1024)
        throw new Error("CSV must be at most 5 MB");
      const form = new FormData();
      form.append("file", file);
      return api<ImportPreview>(`/data/preview/${kind}`, {
        method: "POST",
        body: form,
      });
    },
    onSuccess: (r) => {
      setPreview(r);
      void cache.invalidateQueries({ queryKey: ["imports"] });
    },
  });
  const confirm = useMutation({
    mutationFn: () => post(`/data/imports/${preview?.id}/confirm?confirm=true`),
    onSuccess: () => {
      setPreview(null);
      void cache.invalidateQueries();
      toast("Validated CSV imported");
    },
  });
  const seed = useMutation({
    mutationFn: () =>
      post<{ message?: string; seeded: boolean }>("/data/seed?confirm=true"),
    onSuccess: (r) => {
      toast(
        r.seeded
          ? "Synthetic dataset loaded"
          : (r.message ?? "Existing data preserved"),
      );
      setSeedOpen(false);
      void cache.invalidateQueries();
    },
  });
  return (
    <>
      <PageTitle
        title="Data management"
        description="Bring trustworthy data into your workspace. Preview first, confirm second."
        action={
          <Button onClick={() => setSeedOpen(true)}>
            <Database size={15} />
            Load demo dataset
          </Button>
        }
      />
      <div className="notice">
        <ShieldCheck size={17} />
        CSV uploads are treated as data. Validation never silently changes your
        inventory.
      </div>
      <div className="grid-2 equal">
        <Panel
          title="Upload a dataset"
          subtitle="UTF-8 CSV · maximum 5 MB · up to 50,000 rows"
        >
          <div className="panel-body">
            <label>
              Dataset type
              <select
                value={kind}
                onChange={(e) => {
                  setKind(e.target.value);
                  setPreview(null);
                }}
              >
                <option value="inventory">Inventory products</option>
                <option value="sales">Historical sales</option>
              </select>
            </label>
            <div
              className="dropzone"
              style={{ marginTop: 18 }}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const f = e.dataTransfer.files[0];
                if (f) upload.mutate(f);
              }}
            >
              <Upload size={26} />
              <strong>Drop a CSV here</strong>
              <span>or choose a file to validate and preview</span>
              <input
                type="file"
                aria-label="Upload CSV"
                accept=".csv,text/csv"
                disabled={upload.isPending}
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) upload.mutate(f);
                  e.target.value = "";
                }}
              />
            </div>
            <ErrorBox error={upload.error} />
            {upload.isPending && <Loading />}
          </div>
        </Panel>
        <Panel
          title="Data requirements"
          subtitle="Consistent records make dependable forecasts"
        >
          <div className="panel-body">
            <p className="muted" style={{ fontSize: 12, marginBottom: 15 }}>
              {kind === "inventory"
                ? "Products require SKU, name, category_id, supplier_id, stock levels, prices, and lead time. Imports create new SKUs; edit existing products through Inventory."
                : "Sales require product_id, sale_date (YYYY-MM-DD), quantity_sold, and unit_price. One daily observation per product; missing dates are not assumed to mean zero sales."}
            </p>
            <Button
              onClick={() =>
                void download(
                  `/data/sample/${kind}`,
                  `sample_${kind}.csv`,
                ).catch((e) => toast(e.message))
              }
            >
              <Download size={14} />
              Download synthetic sample
            </Button>
            <p className="muted" style={{ fontSize: 11, margin: "16px 0" }}>
              Sample sales IDs match the seeded products. Existing SKUs and
              product/date duplicates will be rejected.
            </p>
            <Button
              busy={start.isPending}
              onClick={() =>
                start.mutate(
                  {
                    query:
                      "Validate dataset completeness and recent import previews",
                  },
                  { onSuccess: (r) => setRunId(r.id) },
                )
              }
            >
              <ShieldCheck size={14} />
              Run Data Processing Agent
            </Button>
            <ErrorBox error={start.error} />
            {run.data && (
              <div
                className="notice"
                style={{ marginTop: 15, whiteSpace: "pre-wrap" }}
              >
                {run.data.mode} · {run.data.status}
                <br />
                {run.data.state.final_response}
              </div>
            )}
          </div>
        </Panel>
      </div>
      {preview && (
        <Panel
          title="Import preview"
          subtitle={`${preview.row_count} valid rows · ${preview.errors.length} shown errors`}
          action={
            <Badge tone={preview.valid ? "green" : "red"}>
              {preview.valid ? "Ready for review" : "Validation failed"}
            </Badge>
          }
        >
          <div className="panel-body">
            {preview.errors.map((e, i) => (
              <div className="notice error" key={i}>
                Row {e.row}: {e.message}
              </div>
            ))}
            {preview.preview.length > 0 && (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      {Object.keys(preview.preview[0]).map((k) => (
                        <th key={k}>{k}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {preview.preview.map((r, i) => (
                      <tr key={i}>
                        {Object.values(r).map((v, j) => (
                          <td key={j}>{String(v)}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <p className="muted" style={{ fontSize: 11, margin: "15px 0" }}>
              {preview.policy} Only the first 10 valid rows are previewed.
            </p>
            <ErrorBox error={confirm.error} />
            <Button
              className="primary"
              disabled={!preview.valid}
              busy={confirm.isPending}
              onClick={() => confirm.mutate()}
            >
              Confirm import of {preview.row_count} rows
            </Button>
          </div>
        </Panel>
      )}
      <div style={{ marginTop: 22 }}>
        <Panel
          title="Import history"
          subtitle="Validation and confirmation audit trail"
        >
          <ErrorBox error={history.error} />
          {history.isPending ? (
            <Loading />
          ) : history.data?.length ? (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Import reference</th>
                    <th>Type</th>
                    <th>Rows</th>
                    <th>Status</th>
                    <th>Date</th>
                  </tr>
                </thead>
                <tbody>
                  {history.data.map((r) => (
                    <tr key={r.id}>
                      <td>{r.id.slice(0, 8)}</td>
                      <td>{r.kind}</td>
                      <td>{r.row_count}</td>
                      <td>
                        <Badge
                          tone={
                            r.status === "invalid"
                              ? "red"
                              : r.status === "confirmed"
                                ? "green"
                                : "amber"
                          }
                        >
                          {r.status}
                        </Badge>
                      </td>
                      <td>{r.created_at.slice(0, 16).replace("T", " ")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <Empty>
              No uploads yet. Validate a CSV to create an audit record.
            </Empty>
          )}
        </Panel>
      </div>
      <Modal
        open={seedOpen}
        onOpenChange={setSeedOpen}
        title="Load synthetic demonstration data"
      >
        <p className="muted" style={{ margin: "20px 0" }}>
          Load 60 products and 43,800 synthetic sales rows with seed 42.
          Existing products will be preserved; seeding only runs on an empty
          product database.
        </p>
        <ErrorBox error={seed.error} />
        <Button
          className="primary"
          busy={seed.isPending}
          onClick={() => seed.mutate()}
        >
          Confirm demo data load
        </Button>
      </Modal>
    </>
  );
}
