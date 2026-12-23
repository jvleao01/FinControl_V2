import { formatDate, todayISO } from "../lib/dates.js";
import { formatBRL } from "../lib/money.js";

const LIMIT = 6;

export default function UpcomingInvoices({ items, cards }) {
  if (items.length === 0) return <p className="empty">Nenhuma fatura em aberto.</p>;
  const names = new Map(cards.map(({ card }) => [card.id, card.nickname]));
  const today = todayISO();
  return (
    <>
      <ul className="rows">
        {items.slice(0, LIMIT).map((i) => (
          <li key={`${i.card_id}-${i.due_date}`}>
            <span>{names.get(i.card_id)}<small className={i.due_date < today ? "expense" : "muted"}>{i.due_date < today ? "Venceu" : "Vence"} em {formatDate(i.due_date)}</small></span>
            <strong>{formatBRL(i.remaining_cents)}</strong>
          </li>
        ))}
      </ul>
      {items.length > LIMIT && <p className="muted">E mais {items.length - LIMIT} nos meses seguintes.</p>}
    </>
  );
}
