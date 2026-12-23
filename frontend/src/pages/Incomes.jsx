import { useState } from "react";
import IncomeForm, { KINDS } from "../components/IncomeForm.jsx";
import MonthPicker from "../components/MonthPicker.jsx";
import Pager from "../components/Pager.jsx";
import { AnimatedContent, Button, Confirm, LoadState, Modal, Panel, useToast } from "../components/ui/index.js";
import { api, withQuery } from "../lib/api.js";
import { formatDate, todayISO } from "../lib/dates.js";
import { formatBRL } from "../lib/money.js";
import { useLoad } from "../lib/useLoad.js";

export default function Incomes() {
  const [{ month, page }, setView] = useState(() => ({ month: todayISO().slice(0, 7), page: 1 }));
  const [dialog, setDialog] = useState(null);
  const load = useLoad(withQuery("/incomes", { month, page }));
  const toast = useToast();
  const close = () => setDialog(null);
  const done = (message) => {
    close();
    load.reload();
    toast(message);
  };
  const { kind, income } = dialog ?? {};
  return (
    <>
      <AnimatedContent as="header" className="page-header">
        <h1>Entradas</h1>
        <Button onClick={() => setDialog({ kind: "form" })}>Registrar entrada</Button>
      </AnimatedContent>
      <Panel>
        <div className="filters"><MonthPicker month={month} onChange={(value) => setView({ month: value, page: 1 })} /></div>
        <LoadState load={load}>
          {(data) => data.items.length === 0 ? (
            <p className="empty">Nenhuma entrada neste período. Pagamentos de fatura ficam em Cartões, no botão Pagamentos.</p>
          ) : (
            <>
              <p className="table-total">Total: <strong className="income">+{formatBRL(data.total_cents)}</strong></p>
              <table className="records">
                <thead><tr><th>Data</th><th>Descrição</th><th>Origem</th><th className="number">Valor</th><th><span className="sr-only">Ações</span></th></tr></thead>
                <tbody>
                  {data.items.map((i) => (
                    <tr key={i.id}>
                      <td className="cell-date">{formatDate(i.date)}</td>
                      <td className="cell-main">{i.description}</td>
                      <td>{KINDS[i.kind]}</td>
                      <td className="number income">+{formatBRL(i.amount_cents)}</td>
                      <td className="cell-actions">
                        <Button variant="quiet" aria-label={`Editar ${i.description}`} onClick={() => setDialog({ kind: "form", income: i })}>Editar</Button>
                        <Button variant="quiet" aria-label={`Excluir ${i.description}`} onClick={() => setDialog({ kind: "delete", income: i })}>Excluir</Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <Pager page={page} count={data.total_count} onChange={(next) => setView({ month, page: next })} />
            </>
          )}
        </LoadState>
      </Panel>
      {kind === "form" && <Modal title={income ? "Editar entrada" : "Registrar entrada"} onClose={close}><IncomeForm income={income} onDone={done} /></Modal>}
      {kind === "delete" && (
        <Confirm title="Excluir entrada" action="Excluir entrada" onClose={close}
          message={`${income.description}, ${formatBRL(income.amount_cents)}, será excluída.`}
          onConfirm={async () => {
            await api.del(`/incomes/${income.id}`);
            done("Entrada excluída");
          }} />
      )}
    </>
  );
}
