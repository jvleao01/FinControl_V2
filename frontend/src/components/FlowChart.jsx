import { useMemo, useState } from "react";
import { monthName, monthShort } from "../lib/dates.js";
import { formatBRL } from "../lib/money.js";
import ActivityRibbon from "./ActivityRibbon.jsx";

const compact = new Intl.NumberFormat("pt-BR", { notation: "compact", maximumFractionDigits: 1 });
const scale = (cents) => compact.format(cents / 100);
const series = (flow, key) => flow.map((f) => ({ label: monthShort(f.month), title: monthName(f.month), value: f[key] }));

export default function FlowChart({ flow }) {
  // Os dois graficos andam juntos: escolher um mes em um deles muda o outro.
  const [index, setIndex] = useState(flow.length - 1);
  const income = useMemo(() => series(flow, "in_cents"), [flow]);
  const expense = useMemo(() => series(flow, "out_cents"), [flow]);
  const shared = { index, onIndexChange: setIndex, formatValue: formatBRL, formatScale: scale };
  return (
    <>
      <div className="columns flow">
        <ActivityRibbon label="Entrou" data={income} color="var(--income-mark)" {...shared} />
        <ActivityRibbon label="Saiu" data={expense} color="var(--expense-mark)" upIsGood={false} {...shared} />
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
