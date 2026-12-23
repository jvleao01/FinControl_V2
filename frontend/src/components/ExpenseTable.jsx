import { formatDate } from "../lib/dates.js";
import { formatBRL } from "../lib/money.js";
import { useCategories } from "../lib/useCategories.js";
import { Button } from "./ui/index.js";

/** Sem onEdit e onDelete, a tabela e somente leitura. */
export default function ExpenseTable({ items, onEdit, onDelete }) {
  const { nameOf } = useCategories();
  return (
    <table className="records">
      <thead>
        <tr><th>Data</th><th>Descrição</th><th>Tipo</th><th>Pago com</th><th className="number">Valor</th>{onEdit && <th><span className="sr-only">Ações</span></th>}</tr>
      </thead>
      <tbody>
        {items.map((e) => (
          <tr key={e.id}>
            <td className="cell-date">{formatDate(e.date)}</td>
            <td className="cell-main">
              {e.description}
              {e.installment_count > 1 && <small className="muted">Parcela {e.installment_number} de {e.installment_count}</small>}
            </td>
            <td>{nameOf(e.category)}</td>
            <td>{e.card ? `${e.card.nickname} (${e.card.bank_name})` : "Pix"}</td>
            <td className="number expense">{formatBRL(-e.amount_cents)}</td>
            {onEdit && (
              <td className="cell-actions">
                <Button variant="quiet" aria-label={`Editar ${e.description}`} onClick={() => onEdit(e)}>Editar</Button>
                <Button variant="quiet" aria-label={`Excluir ${e.description}`} onClick={() => onDelete(e)}>Excluir</Button>
              </td>
            )}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
