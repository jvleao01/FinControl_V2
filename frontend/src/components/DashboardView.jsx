import { monthName } from "../lib/dates.js";
import { formatBRL } from "../lib/money.js";
import BankCard from "./BankCard.jsx";
import CategoryBreakdown from "./CategoryBreakdown.jsx";
import FlowChart from "./FlowChart.jsx";
import { AnimatedContent, Button, Panel, StatCard } from "./ui/index.js";
import UpcomingInvoices from "./UpcomingInvoices.jsx";

function comparison({ spent_cents: now, previous_spent_cents: before, flow }) {
  if (!before) return "No Pix e nos cartões";
  const month = monthName(flow.at(-2).month).split(" ")[0];
  const change = Math.round(((now - before) / before) * 100);
  if (change === 0) return `Igual a ${month}`;
  return `${Math.abs(change)}% a ${change > 0 ? "mais" : "menos"} que em ${month}`;
}

export default function DashboardView({ data, payLabel, onPay, onHistory }) {
  const { total_cents: total, saved_cents: saved } = data;
  return (
    <div className="stack">
      <AnimatedContent className="stats" stagger={0.08}>
        <StatCard label="Gasto no mês" tone="expense" value={formatBRL(data.spent_cents)} note={comparison(data)} />
        <StatCard label="Disponível" value={formatBRL(data.available_cents)} note="Na conta e guardado" />
        <StatCard label="Total" tone={total < 0 ? "expense" : "accent"} value={formatBRL(total)} note="Disponível menos faturas em aberto">
          {total < 0 && <p className="stat-warning">Você deve mais do que tem disponível</p>}
        </StatCard>
      </AnimatedContent>
      {data.cards.length > 0 && (
        <section aria-labelledby="cartoes-titulo">
          <h2 id="cartoes-titulo" className="section-title">Cartões</h2>
          <AnimatedContent className="wallet" stagger={0.08}>
            {data.cards.map((row) => (
              <BankCard key={row.card.id} card={row.card} debtCents={row.debt_cents} nextInvoice={row.next_invoice}>
                <div className="card-actions">
                  {row.debt_cents > 0 && <Button variant="secondary" onClick={() => onPay(row)}>{payLabel}</Button>}
                  {onHistory && <Button variant="quiet" onClick={() => onHistory(row)}>Pagamentos</Button>}
                </div>
              </BankCard>
            ))}
          </AnimatedContent>
        </section>
      )}
      <Panel title="Dinheiro que entrou e saiu da conta">
        <p className="muted">
          {saved >= 0 ? `Neste mês sobraram ${formatBRL(saved)}.` : `Neste mês saíram ${formatBRL(-saved)} a mais do que entrou.`}
          {" "}Compras no cartão contam quando a fatura é paga.
        </p>
        <FlowChart flow={data.flow} />
      </Panel>
      <div className="columns">
        <Panel title="Gastos do mês por tipo"><CategoryBreakdown items={data.by_category} /></Panel>
        <Panel title="Próximas faturas"><UpcomingInvoices items={data.upcoming} cards={data.cards} /></Panel>
      </div>
    </div>
  );
}
