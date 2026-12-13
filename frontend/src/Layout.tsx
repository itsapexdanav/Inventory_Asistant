import { providerLabel } from "./provider";
import { useState, useEffect } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Boxes,
  LayoutDashboard,
  Package,
  Database,
  ChartNoAxesCombined,
  ShoppingCart,
  Bell,
  Workflow,
  MessageSquare,
  SlidersHorizontal,
  FileBarChart,
  Settings,
  Sun,
  Moon,
  Menu,
  PanelLeftClose,
  ArrowUpRight,
} from "lucide-react";
import { api, apiDocsUrl } from "./api";
import type { Config } from "./types";
import { Badge } from "./ui";
const links = [
  ["", "Overview", LayoutDashboard],
  ["inventory", "Inventory", Package],
  ["data", "Data management", Database],
  ["forecasting", "Demand forecasting", ChartNoAxesCombined],
  ["restocking", "Restocking", ShoppingCart],
  ["alerts", "Alerts & risks", Bell],
  ["agents", "Agent control center", Workflow],
  ["assistant", "AI assistant", MessageSquare],
  ["scenarios", "What-if scenarios", SlidersHorizontal],
  ["reports", "Reports", FileBarChart],
  ["settings", "Settings", Settings],
] as const;
export function applyTheme(value: string) {
  const dark =
    value === "dark" ||
    (value === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  localStorage.setItem("theme", value);
}
export default function Layout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobile, setMobile] = useState(false);
  const [theme, setTheme] = useState(localStorage.getItem("theme") || "system");
  const { data: config } = useQuery({
    queryKey: ["config"],
    queryFn: () => api<Config>("/config"),
  });
  useEffect(() => {
    sessionStorage.removeItem("accessToken");
    applyTheme(theme);
    const m = matchMedia("(prefers-color-scheme: dark)");
    const f = () => applyTheme(theme);
    m.addEventListener("change", f);
    return () => m.removeEventListener("change", f);
  }, [theme]);
  return (
    <div
      className={`app ${collapsed ? "collapsed" : ""} ${mobile ? "mobile-open" : ""}`}
    >
      <aside className="sidebar">
        <NavLink to="/" className="brand">
          <span className="brand-icon">
            <Boxes size={23} />
          </span>
          <span className="brand-name">
            Inventory<span>Assistant</span>
          </span>
        </NavLink>
        <div className="workspace">
          <span className="workspace-avatar">IA</span>
          <div>
            <strong>Retail workspace</strong>
            <small>Academic demonstration</small>
          </div>
          <Badge tone="purple">ESE</Badge>
        </div>
        <span className="nav-label">WORKSPACE</span>
        <nav aria-label="Main navigation">
          {links.map(([path, label, Icon], i) => (
            <div key={path}>
              {i === 6 && (
                <span className="nav-label section-label">INTELLIGENCE</span>
              )}
              <NavLink
                end={path === ""}
                to={`/${path}`}
                title={label}
                onClick={() => setMobile(false)}
              >
                <Icon size={18} />
                <span>{label}</span>
                {path === "assistant" && <span className="new-label">AI</span>}
              </NavLink>
            </div>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="status-dot" />
          <span>Local workspace</span>
          <button
            aria-label="Collapse sidebar"
            onClick={() => setCollapsed(!collapsed)}
          >
            <PanelLeftClose size={17} />
          </button>
        </div>
      </aside>
      {mobile && (
        <button
          className="mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setMobile(false)}
        />
      )}
      <div className="main">
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="mobile-toggle"
              aria-label="Open navigation"
              onClick={() => setMobile(true)}
            >
              <Menu size={20} />
            </button>
            <span>Workspace</span>
            <span>/</span>
            <strong>Inventory Assistant</strong>
          </div>
          <div className="top-actions">
            <Badge tone={config?.agent_mode === "live" ? "green" : "amber"}>
              <i className="dot" />
              {!config
                ? "Connecting?"
                : config.agent_mode === "live"
                  ? `${providerLabel(config.llm_provider)} - Live mode`
                  : "Fallback mode"}
            </Badge>
            <a
              className="docs-link"
              href={apiDocsUrl}
              target="_blank"
              rel="noreferrer"
            >
              API docs <ArrowUpRight size={14} />
            </a>
            <button
              aria-label="Toggle theme"
              onClick={() =>
                setTheme(
                  document.documentElement.dataset.theme === "dark"
                    ? "light"
                    : "dark",
                )
              }
            >
              {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
            </button>
            <div className="avatar">IA</div>
          </div>
        </header>
        <main id="main-content">
          <Outlet />
        </main>
        <footer>
          Inventory Assistant{" "}
          <span>
            Intelligent Inventory &amp; Demand Planning · Academic project
          </span>
          <span>Local drafts · Human oversight</span>
        </footer>
      </div>
    </div>
  );
}
