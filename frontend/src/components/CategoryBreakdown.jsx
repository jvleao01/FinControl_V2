import { formatBRL } from "../lib/money.js";
import { useCategories } from "../lib/useCategories.js";

export default function CategoryBreakdown({ items }) {
  const { nameOf } = useCategories();
  if (items.length === 0) return <p className="empty">Nenhum gasto neste mês.</p>;
  const largest = items[0].amount_cents;
  return (
    <ul className="breakdown">
      {items.map((item) => (
        <li key={item.category}>
          <span>{nameOf(item.category)}</span>
          <strong>{formatBRL(item.amount_cents)}</strong>
          <span className="bar" aria-hidden="true"><i style={{ width: `${(item.amount_cents / largest) * 100}%` }} /></span>
        </li>
      ))}
    </ul>
  );
}
