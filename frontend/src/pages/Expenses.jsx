import { useEffect, useState } from "react";
import ExpenseForm from "../components/ExpenseForm.jsx";
import ExpenseTable from "../components/ExpenseTable.jsx";
import MonthPicker from "../components/MonthPicker.jsx";
import Pager from "../components/Pager.jsx";
import { AnimatedContent, Button, Confirm, Field, LoadState, Modal, Panel, useToast } from "../components/ui/index.js";
import { api, withQuery } from "../lib/api.js";
import { todayISO } from "../lib/dates.js";
import { formatBRL } from "../lib/money.js";
import { useCategories } from "../lib/useCategories.js";
import { useLoad } from "../lib/useLoad.js";

const INITIAL = { month: "", category: "", method: "", search: "", page: 1 };

export default function Expenses() {
  const [filters, setFilters] = useState(() => ({ ...INITIAL, month: todayISO().slice(0, 7) }));
  const [typed, setTyped] = useState("");
  const [dialog, setDialog] = useState(null);
  const toast = useToast();
  const { list: categories } = useCategories();
  const cards = useLoad("/cards").data ?? [];
  const set = (change) => setFilters((f) => ({ ...f, page: 1, ...change }));

  useEffect(() => {
    const timer = setTimeout(() => setFilters((f) => (f.search === typed.trim() ? f : { ...f, page: 1, search: typed.trim() })), 300);
    return () => clearTimeout(timer);
  }, [typed]);

  const { month, category, method, search, page } = filters;
  const load = useLoad(withQuery("/expenses", {
    month, category, search, page, pix: method === "pix", card_id: method === "pix" ? "" : method,
  }));
  const close = () => setDialog(null);
  const done = (message) => () => {
    close();
    load.reload();
    toast(message);
  };
  const { kind, expense } = dialog ?? {};
  return (
    <>
      <AnimatedContent as="header" className="page-header">
        <h1>Gastos</h1>
        <Button onClick={() => setDialog({ kind: "new" })}>Registrar gasto</Button>
      </AnimatedContent>
      <Panel>
        <div className="filters">
          <MonthPicker month={month} onChange={(value) => set({ month: value })} />
          <div className="form-row">
            <Field label="Buscar"><input type="search" value={typed} onChange={(e) => setTyped(e.target.value)} maxLength={120} /></Field>
            <Field label="Tipo">
              <select value={category} onChange={(e) => set({ category: e.target.value })}>
                <option value="">Todos</option>
                {categories.map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
              </select>
            </Field>
            <Field label="Pago com">
              <select value={method} onChange={(e) => set({ method: e.target.value })}>
                <option value="">Todos</option><option value="pix">Pix</option>
                {cards.map((c) => <option key={c.id} value={c.id}>{c.nickname}</option>)}
              </select>
            </Field>
          </div>
        </div>
        <LoadState load={load}>
          {(data) => data.items.length === 0 ? (
            <p className="empty">Nenhum gasto encontrado neste filtro.</p>
          ) : (
            <>
              <p className="table-total">Total: <strong className="expense">{formatBRL(-data.total_cents)}</strong></p>
              <ExpenseTable items={data.items} onEdit={(e) => setDialog({ kind: "edit", expense: e })} onDelete={(e) => setDialog({ kind: "delete", expense: e })} />
              <Pager page={page} count={data.total_count} onChange={(next) => set({ page: next })} />
            </>
          )}
        </LoadState>
      </Panel>
      {kind === "new" && <Modal title="Registrar gasto" onClose={close}><ExpenseForm onDone={done("Gasto registrado")} /></Modal>}
      {kind === "edit" && <Modal title="Editar gasto" onClose={close}><ExpenseForm expense={expense} onDone={done("Gasto salvo")} /></Modal>}
      {kind === "delete" && (
        <Confirm title="Excluir gasto" action="Excluir gasto" onClose={close}
          message={expense.installment_count > 1
            ? `As ${expense.installment_count} parcelas de ${expense.description} serão excluídas.`
            : `${expense.description}, ${formatBRL(expense.amount_cents)}, será excluído.`}
          onConfirm={async () => {
            await api.del(`/expenses/${expense.id}`);
            done("Gasto excluído")();
          }} />
      )}
    </>
  );
}
