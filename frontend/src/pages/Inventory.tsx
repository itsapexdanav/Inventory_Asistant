import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Download, Pencil, Archive, History } from "lucide-react";
import { api, download, money } from "../api";
import { useCatalog } from "../hooks";
import type { Product } from "../types";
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
const schema = z.object({
  sku: z.string().min(1).max(80),
  name: z.string().min(1).max(150),
  category_id: z.number().int().positive(),
  supplier_id: z.number().int().positive(),
  description: z.string(),
  current_stock: z.number().int().min(0),
  minimum_stock: z.number().int().min(0),
  safety_stock: z.number().int().min(0),
  unit_cost: z.number().min(0),
  selling_price: z.number().min(0),
  supplier_lead_time_days: z.number().int().min(0).max(365),
});
type Form = z.infer<typeof schema>;
function ProductForm({
  product,
  onDone,
}: {
  product: Product | null;
  onDone: () => void;
}) {
  const { data: catalog } = useCatalog();
  const cache = useQueryClient();
  const toast = useToast();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<Form>({
    resolver: zodResolver(schema),
    defaultValues: product
      ? {
          ...product,
          unit_cost: Number(product.unit_cost),
          selling_price: Number(product.selling_price),
        }
      : {
          sku: "",
          name: "",
          description: "",
          category_id: 1,
          supplier_id: 1,
          current_stock: 0,
          minimum_stock: 10,
          safety_stock: 5,
          unit_cost: 0,
          selling_price: 0,
          supplier_lead_time_days: 7,
        },
  });
  const save = useMutation({
    mutationFn: (values: Form) =>
      api<Product>(product ? `/products/${product.id}` : "/products", {
        method: product ? "PUT" : "POST",
        body: JSON.stringify({
          ...values,
          unit_cost: values.unit_cost.toFixed(2),
          selling_price: values.selling_price.toFixed(2),
        }),
      }),
    onSuccess: () => {
      void cache.invalidateQueries();
      toast("Product saved");
      onDone();
    },
  });
  return (
    <form onSubmit={handleSubmit((v) => save.mutate(v))}>
      <div className="form-grid">
        {(["sku", "name"] as const).map((k) => (
          <label key={k}>
            {k === "sku" ? "SKU" : "Product name"}
            <input {...register(k)} />
            {errors[k] && (
              <span className="field-error">{errors[k]?.message}</span>
            )}
          </label>
        ))}
        <label>
          Category
          <select {...register("category_id", { valueAsNumber: true })}>
            {catalog?.categories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Supplier
          <select {...register("supplier_id", { valueAsNumber: true })}>
            {catalog?.suppliers.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </label>
        {(
          [
            { key: "current_stock", label: "Current stock" },
            { key: "minimum_stock", label: "Minimum stock" },
            { key: "safety_stock", label: "Safety stock (units)" },
            {
              key: "supplier_lead_time_days",
              label: "Supplier lead time (days)",
            },
            { key: "unit_cost", label: "Unit cost (INR)" },
            { key: "selling_price", label: "Selling price (INR)" },
          ] as const
        ).map((f) => (
          <label key={f.key}>
            {f.label}
            <input
              type="number"
              min="0"
              step={
                f.key.includes("cost") || f.key.includes("price") ? ".01" : "1"
              }
              {...register(f.key, { valueAsNumber: true })}
            />
            {errors[f.key] && (
              <span className="field-error">{errors[f.key]?.message}</span>
            )}
          </label>
        ))}
        <label className="full">
          Description
          <textarea {...register("description")} />
        </label>
      </div>
      <ErrorBox error={save.error} />
      <Button className="primary" type="submit" busy={save.isPending}>
        Save product
      </Button>
    </form>
  );
}
export default function Inventory() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [status, setStatus] = useState("");
  const [sort, setSort] = useState("name");
  const [page, setPage] = useState(1);
  const [edit, setEdit] = useState<Product | null>(null);
  const [open, setOpen] = useState(false);
  const [archive, setArchive] = useState<Product | null>(null);
  const [history, setHistory] = useState<Product | null>(null);
  const cache = useQueryClient();
  const toast = useToast();
  const catalog = useCatalog();
  const query = useQuery({
    queryKey: ["products", search, category, status, sort, page],
    queryFn: () =>
      api<{ items: Product[]; total: number }>(
        `/products?search=${encodeURIComponent(search)}&category_id=${category || ""}&status=${status}&sort=${sort}&page=${page}`.replace(
          "category_id=&",
          "",
        ),
      ),
  });
  const movements = useQuery({
    queryKey: ["movements", history?.id],
    queryFn: () =>
      api<
        { id: number; quantity: number; reason: string; created_at: string }[]
      >(`/products/${history?.id}/movements`),
    enabled: !!history,
  });
  const remove = useMutation({
    mutationFn: (id: number) =>
      api(`/products/${id}?confirm=true`, { method: "DELETE" }),
    onSuccess: () => {
      setArchive(null);
      void cache.invalidateQueries();
      toast("Product archived; historical records preserved");
    },
  });
  return (
    <>
      <PageTitle
        title="Inventory management"
        description="Manage products, monitor stock, and keep every change accountable."
        action={
          <div className="inline-actions">
            <Button
              onClick={() =>
                void download("/reports/inventory/csv", "inventory.csv").catch(
                  (e) => toast(e.message),
                )
              }
            >
              <Download size={14} />
              Export CSV
            </Button>
            <Button
              className="primary"
              onClick={() => {
                setEdit(null);
                setOpen(true);
              }}
            >
              <Plus size={15} />
              Add product
            </Button>
          </div>
        }
      />
      <Panel>
        <div className="toolbar">
          <label className="grow">
            Search products
            <input
              placeholder="Search name or SKU…"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </label>
          <label>
            Category
            <select
              value={category}
              onChange={(e) => {
                setCategory(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All categories</option>
              {catalog.data?.categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Stock status
            <select
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All statuses</option>
              <option value="healthy">Healthy</option>
              <option value="low">Low stock</option>
              <option value="out">Out of stock</option>
            </select>
          </label>
          <label>
            Sort by
            <select value={sort} onChange={(e) => setSort(e.target.value)}>
              <option value="name">Product name</option>
              <option value="sku">SKU</option>
              <option value="current_stock">Current stock</option>
              <option value="unit_cost">Unit cost</option>
            </select>
          </label>
        </div>
        <ErrorBox error={query.error} retry={() => void query.refetch()} />
        {query.isPending ? (
          <Loading />
        ) : query.data?.items.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Category</th>
                  <th>On hand</th>
                  <th>Coverage</th>
                  <th>Unit cost</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {query.data.items.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <strong>{p.name}</strong>
                      <small>{p.sku}</small>
                    </td>
                    <td>{p.category}</td>
                    <td>
                      {p.current_stock} <small>Min. {p.minimum_stock}</small>
                    </td>
                    <td>
                      {p.coverage_days === null
                        ? "No sales"
                        : `${p.coverage_days} days`}
                    </td>
                    <td>{money(p.unit_cost)}</td>
                    <td>
                      <Badge
                        tone={
                          p.status === "healthy"
                            ? "green"
                            : p.status === "low"
                              ? "amber"
                              : "red"
                        }
                      >
                        {p.status === "out"
                          ? "Out of stock"
                          : p.status === "low"
                            ? "Low stock"
                            : "Healthy"}
                      </Badge>
                    </td>
                    <td>
                      <div className="row-actions">
                        <button
                          aria-label={`Edit ${p.name}`}
                          onClick={() => {
                            setEdit(p);
                            setOpen(true);
                          }}
                        >
                          <Pencil size={14} />
                        </button>
                        <button
                          aria-label={`Movement history ${p.name}`}
                          onClick={() => setHistory(p)}
                        >
                          <History size={14} />
                        </button>
                        <button
                          aria-label={`Archive ${p.name}`}
                          onClick={() => setArchive(p)}
                        >
                          <Archive size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty>
            No products match. Adjust filters or load data in Data management.
          </Empty>
        )}
        <div className="pagination">
          <span>
            {query.data?.total ?? 0} products · page {page}
          </span>
          <div className="inline-actions">
            <Button disabled={page === 1} onClick={() => setPage((p) => p - 1)}>
              Previous
            </Button>
            <Button
              disabled={page * 20 >= (query.data?.total ?? 0)}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </Button>
          </div>
        </div>
      </Panel>
      <Modal
        open={open}
        onOpenChange={setOpen}
        title={edit ? "Edit product" : "Add product"}
      >
        {open && <ProductForm product={edit} onDone={() => setOpen(false)} />}
      </Modal>
      <Modal
        open={!!archive}
        onOpenChange={() => setArchive(null)}
        title="Archive product?"
      >
        <p style={{ margin: "20px 0", fontSize: 13 }}>
          Archive {archive?.name}? Sales and movement history will remain
          available.
        </p>
        <ErrorBox error={remove.error} />
        <Button
          className="danger"
          busy={remove.isPending}
          onClick={() => archive && remove.mutate(archive.id)}
        >
          Confirm archive
        </Button>
      </Modal>
      <Modal
        open={!!history}
        onOpenChange={() => setHistory(null)}
        title={`Movement history · ${history?.name ?? ""}`}
      >
        <ErrorBox error={movements.error} />
        {movements.isPending ? (
          <Loading />
        ) : movements.data?.length ? (
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Change</th>
                <th>Reason</th>
              </tr>
            </thead>
            <tbody>
              {movements.data.map((m) => (
                <tr key={m.id}>
                  <td>{m.created_at.slice(0, 10)}</td>
                  <td>
                    {m.quantity > 0 ? "+" : ""}
                    {m.quantity}
                  </td>
                  <td>{m.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <Empty>
            No adjustments recorded. Synthetic seed balances are opening
            snapshots.
          </Empty>
        )}
      </Modal>
    </>
  );
}
