import { useEffect, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Send, Plus, MessageSquare } from "lucide-react";
import { api, post } from "../api";
import { useRun } from "../hooks";
import type { Session, ChatMessage } from "../types";
import { Badge, Button, Empty, ErrorBox, PageTitle, Panel } from "../ui";
export default function Assistant() {
  const [session, setSession] = useState("");
  const [input, setInput] = useState("");
  const [runId, setRunId] = useState("");
  const run = useRun(runId);
  const cache = useQueryClient();
  const active =
    !!runId && ["queued", "running"].includes(run.data?.status ?? "queued");
  const sessions = useQuery({
    queryKey: ["sessions"],
    queryFn: () => api<Session[]>("/assistant/sessions"),
  });
  const messages = useQuery({
    queryKey: ["messages", session],
    queryFn: () =>
      api<ChatMessage[]>(`/assistant/sessions/${session}/messages`),
    enabled: !!session,
    refetchInterval: active ? 900 : false,
  });
  const create = useMutation({
    mutationFn: () => post<Session>("/assistant/sessions"),
    onSuccess: (s) => {
      setSession(s.id);
      void sessions.refetch();
    },
  });
  const send = useMutation({
    mutationFn: async (query: string) => {
      let sid = session;
      if (!sid) {
        const s = await post<Session>("/assistant/sessions");
        sid = s.id;
        setSession(sid);
      }
      return post<{ id: string }>("/assistant/query", {
        query,
        session_id: sid,
      });
    },
    onSuccess: (r) => {
      setRunId(r.id);
      setInput("");
      void cache.invalidateQueries({ queryKey: ["messages"] });
      void sessions.refetch();
    },
  });
  useEffect(() => {
    if (run.data && !["queued", "running"].includes(run.data.status))
      void cache.invalidateQueries({ queryKey: ["messages"] });
  }, [run.data?.status, run.data, cache]);
  const suggestions = [
    "Which products are low in stock?",
    "Forecast Wireless Mouse demand for 30 days.",
    "Prepare a purchasing plan for next month.",
    "Which products are at risk of stockout?",
  ];
  return (
    <>
      <PageTitle
        title="AI inventory assistant"
        description="Ask a business question. Your supervisor connects the relevant agents and data."
        action={
          <Button
            busy={create.isPending}
            onClick={() => {
              setRunId("");
              create.mutate();
            }}
          >
            <Plus size={15} />
            New conversation
          </Button>
        }
      />
      <div className="grid-2">
        <div>
          <Panel
            title="Inventory conversation"
            subtitle="Responses are grounded in your database and numerical tools"
            action={
              <Badge tone={run.data?.mode === "live" ? "green" : "amber"}>
                {run.data?.mode ?? "Mode shown after execution"}
              </Badge>
            }
          >
            <div className="chat">
              <div className="chat-body">
                {messages.data?.length ? (
                  messages.data.map((m) => (
                    <div className={`chat-message ${m.role}`} key={m.id}>
                      <small>
                        {m.role === "user" ? "You" : "Inventory Assistant"}
                      </small>
                      {m.content}
                      {m.run_id && m.role === "assistant" && (
                        <div style={{ marginTop: 8 }}>
                          <Link to={`/agents?run=${m.run_id}`}>
                            Inspect agent execution →
                          </Link>
                        </div>
                      )}
                    </div>
                  ))
                ) : (
                  <Empty>
                    <MessageSquare
                      size={28}
                      style={{ margin: "0 auto 16px", color: "#6366f1" }}
                    />
                    <h3>What would you like to understand?</h3>
                    <p>
                      Explore stock risks, future sales, and purchasing
                      decisions.
                    </p>
                  </Empty>
                )}
                {active && (
                  <div className="notice" role="status">
                    Agents are working with your inventory data…
                  </div>
                )}
              </div>
              <div className="suggestions">
                {suggestions.map((s) => (
                  <button
                    key={s}
                    disabled={active || send.isPending}
                    onClick={() => send.mutate(s)}
                  >
                    {s}
                  </button>
                ))}
              </div>
              <form
                className="chat-compose"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (input.trim()) send.mutate(input.trim());
                }}
              >
                <input
                  aria-label="Ask an inventory question"
                  placeholder="Ask about your inventory…"
                  value={input}
                  maxLength={2000}
                  minLength={2}
                  required
                  onChange={(e) => setInput(e.target.value)}
                  disabled={active}
                />
                <Button
                  className="primary"
                  type="submit"
                  busy={send.isPending || active}
                  aria-label="Send question"
                >
                  <Send size={17} />
                </Button>
              </form>
            </div>
          </Panel>
          <ErrorBox error={send.error ?? messages.error ?? create.error} />
          {runId && (
            <div className="notice" style={{ marginTop: 15 }}>
              <Badge>{run.data?.status ?? "queued"}</Badge>
              <span>
                {run.data?.state.completed_agents?.join(" → ") ||
                  "Supervisor is preparing the execution"}
              </span>
              <Link to={`/agents?run=${runId}`}>View timeline →</Link>
            </div>
          )}
          {run.data?.state.warnings?.map((w, i) => (
            <div className="notice" key={i}>
              {w}
            </div>
          ))}
          {run.data?.state.errors?.map((e, i) => (
            <div className="notice error" key={i}>
              {e}
            </div>
          ))}
        </div>
        <Panel title="Conversations" subtitle="Saved locally in your workspace">
          <ErrorBox error={sessions.error} />
          <div className="mini-list">
            {sessions.data?.map((s) => (
              <button
                key={s.id}
                disabled={active}
                className="mini-row"
                style={{
                  width: "100%",
                  justifyContent: "start",
                  textAlign: "left",
                  borderWidth: "0 0 1px",
                  borderRadius: 0,
                  background:
                    session === s.id ? "var(--surface2)" : "transparent",
                }}
                onClick={() => {
                  setSession(s.id);
                  setRunId("");
                }}
              >
                <MessageSquare size={16} />
                <div>
                  <p>{s.title}</p>
                  <small>
                    {s.created_at.slice(0, 16).replace("T", " ")} ·{" "}
                    {s.id.slice(0, 6)}
                  </small>
                </div>
              </button>
            ))}
            {!sessions.data?.length && (
              <Empty>Your conversations will appear here.</Empty>
            )}
          </div>
        </Panel>
      </div>
    </>
  );
}
