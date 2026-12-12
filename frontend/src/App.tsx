import { lazy, Suspense } from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import Layout from "./Layout";
import { Empty, Loading } from "./ui";
const Overview = lazy(() => import("./pages/Overview"));
const Inventory = lazy(() => import("./pages/Inventory"));
const DataManagement = lazy(() => import("./pages/DataManagement"));
const Forecasting = lazy(() => import("./pages/Forecasting"));
const Restocking = lazy(() => import("./pages/Restocking"));
const Alerts = lazy(() =>
  import("./pages/Planning").then((m) => ({ default: m.Alerts })),
);
const Scenarios = lazy(() =>
  import("./pages/Planning").then((m) => ({ default: m.Scenarios })),
);
const Agents = lazy(() => import("./pages/Agents"));
const Assistant = lazy(() => import("./pages/Assistant"));
const Reports = lazy(() =>
  import("./pages/Workspace").then((m) => ({ default: m.Reports })),
);
const Settings = lazy(() =>
  import("./pages/Workspace").then((m) => ({ default: m.Settings })),
);
export default function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<Loading />}>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Overview />} />
            <Route path="inventory" element={<Inventory />} />
            <Route path="data" element={<DataManagement />} />
            <Route path="forecasting" element={<Forecasting />} />
            <Route path="restocking" element={<Restocking />} />
            <Route path="alerts" element={<Alerts />} />
            <Route path="scenarios" element={<Scenarios />} />
            <Route path="agents" element={<Agents />} />
            <Route path="assistant" element={<Assistant />} />
            <Route path="reports" element={<Reports />} />
            <Route path="settings" element={<Settings />} />
            <Route
              path="*"
              element={
                <Empty>
                  Page not found. <a href="/">Return to overview</a>
                </Empty>
              }
            />
          </Route>
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
