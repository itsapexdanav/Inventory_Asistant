import { useEffect, useState } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Play, Workflow, Clock } from "lucide-react";
import { api } from "../api";
import { useRun, useStartRun } from "../hooks";
import type { AgentEvent, Run } from "../types";
import {
  Badge,
  Button,
  Empty,
  ErrorBox,
  Loading,
  PageTitle,
  Panel,
} from "../ui";
export function RunDetails({ id }: { id: string }) {
  const run = useRun(id);
  const active = ["queued", "running"].includes(run.data?.status ?? "queued");
  const events = useQuery({
    queryKey: ["events", id],
    queryFn: () => api<AgentEvent[]>(`/agents/runs/${id}/events`),
    enabled: !!id,
    refetchInterval: active ? 900 : false,
  });
  const status = run.data?.status;
  const refreshEvents = events.refetch;
  useEffect(() => {
    // A fast run can finish between event polls; fetch its final event snapshot.
    if (status && !active) void refreshEvents();
  }, [status, active, refreshEvents]);
  return (
    <>
      <ErrorBox error={run.error ?? events.error} />
      {run.data && (
        <>
          <div className="notice">
            <Workflow size={16} />
            <strong>{run.data.status.replaceAll("_", " ")}</strong>
            <Badge tone={run.data.mode === "live" ? "green" : "amber"}>
              {run.data.mode}
            </Badge>
            <span>
              {run.data.state.llm_provider &&
                `${run.data.state.llm_provider} / ${run.data.state.llm_model} / `}
              Run {id.slice(0, 8)}
            </span>
            {run.data.status === "awaiting_approval" && (
              <Link to="/restocking">Review purchase drafts →</Link>
            )}
          </div>
          {run.data.state.warnings?.map((w, i) => (
            <div className="notice" key={i}>
              {w}
            </div>
          ))}
          {run.data.state.errors?.map((w, i) => (
            <div className="notice error" role="alert" key={i}>
              {w}
            </div>
          ))}
          <Panel
            title="Execution timeline"
            subtitle="Persisted routing decisions and real tool activity"
            action={<Badge>{events.data?.length ?? 0} events</Badge>}
          >
            <div className="timeline">
              {events.data?.map((e) => (
                <div
                  key={e.id}
                  className={`event ${e.success ? "" : "failure"}`}
                >
                  <div className="event-head">
                    <strong>{e.agent}</strong>
                    <Badge tone={e.success ? "green" : "red"}>
                      {e.event_type.replaceAll("_", " ")}
                    </Badge>
                    <small>
                      <Clock size={10} style={{ display: "inline" }} />{" "}
                      {e.duration_ms} ms
                    </small>
                  </div>
                  <p>
                    {e.tool && <strong>{e.tool} · </strong>}
                    {e.summary}
                  </p>
                </div>
              ))}
              {!events.data?.length && (
                <Empty>
                  {active
                    ? "Workflow queued. Waiting for its first event…"
                    : "No events recorded."}
                </Empty>
              )}
            </div>
          </Panel>
          {run.data.state.final_response && (
            <Panel
              title="Grounded result"
              subtitle="Observed inventory, calculated values and forecasts are labelled"
            >
              <div
                className="panel-body"
                style={{ fontSize: 12, whiteSpace: "pre-wrap" }}
              >
                {run.data.state.final_response}
              </div>
            </Panel>
          )}
          <details>
            <summary>Inspect shared state and structured tool outputs</summary>
            <pre className="result-json">
              {JSON.stringify(run.data.state, null, 2)}
            </pre>
          </details>
        </>
      )}
    </>
  );
}
export default function Agents() {
  const [params, setParams] = useSearchParams();
  const [query, setQuery] = useState("Which products are low in stock?");
  const selected = params.get("run") ?? "";
  const start = useStartRun();
  const definitions = useQuery({
    queryKey: ["definitions"],
    queryFn: () =>
      api<Record<string, { role: string; objective: string; tools: string[] }>>(
        "/agents/definitions",
      ),
  });
  const history = useQuery({
    queryKey: ["runs"],
    queryFn: () => api<Run[]>("/agents/runs"),
    refetchInterval: 3000,
  });
  return (
    <>
      <PageTitle
        title="Agent control center"
        description="Follow the supervisor’s plan, specialist actions, and calculated results."
        action={<Badge tone="purple">6 primary agents</Badge>}
      />
      <div className="agent-grid" style={{ marginBottom: 22 }}>
        {definitions.data &&
          Object.entries(definitions.data).map(([key, a], i) => (
            <Panel key={key}>
              <div className="agent-card">
                <div className="inline-actions">
                  <span className="agent-avatar">0{i + 1}</span>
                  <h3>{a.role}</h3>
                </div>
                <p>{a.objective}</p>
                <Badge tone={key === "supervisor" ? "purple" : "green"}>
                  {key === "supervisor"
                    ? "Conditional routing"
                    : `${a.tools.length} permitted tools`}
                </Badge>
              </div>
            </Panel>
          ))}
      </div>
      <ErrorBox error={definitions.error} />
      <Panel
        title="Start a workflow"
        subtitle="The supervisor selects relevant specialists for your objective"
      >
        <form
          className="toolbar"
          onSubmit={(e) => {
            e.preventDefault();
            start.mutate(
              { query },
              {
                onSuccess: (r) => {
                  setParams({ run: r.id });
                  void history.refetch();
                },
              },
            );
          }}
        >
          <label className="grow">
            Inventory objective
            <input
              required
              minLength={2}
              maxLength={2000}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
          <Button type="submit" className="primary" busy={start.isPending}>
            <Play size={14} />
            Run workflow
          </Button>
        </form>
      </Panel>
      <ErrorBox error={start.error} />
      <div className="grid-2" style={{ marginTop: 22 }}>
        <div className="section-stack">
          {selected ? (
            <RunDetails id={selected} />
          ) : (
            <Panel>
              <Empty>
                Start a workflow or select a run to inspect its execution.
              </Empty>
            </Panel>
          )}
        </div>
        <Panel
          className="execution-history"
          title="Execution history"
          subtitle="Select a run to inspect its evidence"
        >
          <ErrorBox error={history.error} />
          {history.isPending ? (
            <Loading />
          ) : (
            <div className="mini-list">
              {history.data?.map((r) => (
                <button
                  key={r.id}
                  className="mini-row"
                  style={{
                    width: "100%",
                    textAlign: "left",
                    background:
                      r.id === selected ? "var(--surface2)" : "transparent",
                    borderRadius: 0,
                    borderWidth: "0 0 1px",
                    justifyContent: "start",
                  }}
                  onClick={() => setParams({ run: r.id })}
                >
                  <span className="agent-avatar">
                    <Workflow size={15} />
                  </span>
                  <div>
                    <p>{r.query.slice(0, 50)}</p>
                    <small>
                      {r.id.slice(0, 8)} · {r.mode}
                    </small>
                  </div>
                  <Badge tone={r.status === "failed" ? "red" : "green"}>
                    {r.status.replaceAll("_", " ")}
                  </Badge>
                </button>
              ))}
              {!history.data?.length && <Empty>No executions yet.</Empty>}
            </div>
          )}
        </Panel>
      </div>
    </>
  );
}
