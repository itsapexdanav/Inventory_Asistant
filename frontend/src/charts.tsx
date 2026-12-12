import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  ReferenceLine,
} from "recharts";
import type { Forecast, Point } from "./types";
export function SalesChart({ data }: { data: Point[] }) {
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart
          data={data}
          margin={{ left: 0, right: 15, top: 12, bottom: 0 }}
        >
          <defs>
            <linearGradient id="salesFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#6366f1" stopOpacity={0.16} />
              <stop offset="100%" stopColor="#6366f1" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid vertical={false} strokeDasharray="3 3" />
          <XAxis
            dataKey="date"
            tickFormatter={(s) => String(s).slice(5)}
            minTickGap={35}
            axisLine={false}
            tickLine={false}
          />
          <YAxis axisLine={false} tickLine={false} width={40} />
          <Tooltip />
          <Area
              isAnimationActive={false}
            name="Units sold"
            type="monotone"
            dataKey="quantity"
            stroke="#6366f1"
            fill="url(#salesFill)"
            strokeWidth={2}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
export function ForecastChart({ data }: { data: Forecast }) {
  const rows = [
    ...data.history.map((p) => ({
      date: p.date,
      observed: p.quantity,
      forecast: undefined as number | undefined,
    })),
    ...data.forecast.map((p) => ({
      date: p.date,
      observed: undefined as number | undefined,
      forecast: p.quantity,
    })),
  ];
  rows[data.history.length - 1].forecast = data.history.at(-1)?.quantity;
  return (
    <>
      <div className="chart" style={{ height: 320 }}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows} margin={{ right: 20, left: 0, top: 15 }}>
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis
              dataKey="date"
              tickFormatter={(s) => String(s).slice(5)}
              minTickGap={45}
              axisLine={false}
              tickLine={false}
            />
            <YAxis width={40} axisLine={false} tickLine={false} />
            <Tooltip />
            <ReferenceLine
              x={data.history.at(-1)?.date}
              stroke="#94a3b8"
              strokeDasharray="4 4"
            />
            <Line
              isAnimationActive={false}
              name="Observed sales"
              dataKey="observed"
              stroke="#6366f1"
              dot={false}
              strokeWidth={2}
            />
            <Line
              isAnimationActive={false}
              name="Forecast"
              dataKey="forecast"
              stroke="#14b8a6"
              dot={false}
              strokeWidth={2}
              strokeDasharray="5 3"
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <div className="chart-key">
        <span>
          <i />
          Observed sales
        </span>
        <span>
          <i className="teal" />
          Forecast
        </span>
        <span>Boundary: {data.history.at(-1)?.date}</span>
      </div>
    </>
  );
}
