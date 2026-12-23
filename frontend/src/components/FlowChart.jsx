import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { monthName, monthShort } from "../lib/dates.js";
import { formatBRL } from "../lib/money.js";

const compact = new Intl.NumberFormat("pt-BR", { notation: "compact", maximumFractionDigits: 1 });

function FlowTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const row = payload[0].payload;
  return (
    <div className="chart-tooltip">
      <strong>{monthName(row.month)}</strong>
      <p><i className="key key-income" />Entrou {formatBRL(row.in_cents)}</p>
      <p><i className="key key-expense" />Saiu {formatBRL(row.out_cents)}</p>
    </div>
  );
}

export default function FlowChart({ flow }) {
  return (
    <>
      <p className="legend"><span><i className="key key-income" />Entrou</span><span><i className="key key-expense" />Saiu</span></p>
      <div className="chart" aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={flow} barGap={2} margin={{ top: 8, right: 0, bottom: 0, left: 0 }} accessibilityLayer={false}>
            <CartesianGrid vertical={false} stroke="var(--line)" />
            <XAxis dataKey="month" tickFormatter={monthShort} tickLine={false} axisLine={{ stroke: "var(--line)" }} tick={{ fill: "var(--muted)", fontSize: 13 }} />
            <YAxis width={52} tickFormatter={(cents) => compact.format(cents / 100)} tickLine={false} axisLine={false} tick={{ fill: "var(--muted)", fontSize: 13 }} />
            <Tooltip content={<FlowTooltip />} cursor={{ fill: "var(--raised)" }} />
            <Bar dataKey="in_cents" fill="var(--income-mark)" radius={[4, 4, 0, 0]} maxBarSize={22} isAnimationActive={false} />
            <Bar dataKey="out_cents" fill="var(--expense-mark)" radius={[4, 4, 0, 0]} maxBarSize={22} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <details className="chart-table">
        <summary>Ver valores em tabela</summary>
        <table>
          <thead><tr><th>Mês</th><th className="number">Entrou</th><th className="number">Saiu</th></tr></thead>
          <tbody>{flow.map((f) => <tr key={f.month}><td>{monthName(f.month)}</td><td className="number">{formatBRL(f.in_cents)}</td><td className="number">{formatBRL(f.out_cents)}</td></tr>)}</tbody>
        </table>
      </details>
    </>
  );
}
