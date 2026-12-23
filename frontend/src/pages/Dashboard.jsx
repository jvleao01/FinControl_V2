import { useState } from "react";
import { Link } from "react-router";
import DashboardView from "../components/DashboardView.jsx";
import ExpenseForm from "../components/ExpenseForm.jsx";
import PaymentForm from "../components/PaymentForm.jsx";
import { AnimatedContent, Button, LoadState, Modal, Panel, useToast } from "../components/ui/index.js";
import { monthName } from "../lib/dates.js";
import { useLoad } from "../lib/useLoad.js";

const isEmpty = (d) => !d.cards.length && !d.spent_cents && !d.available_cents && d.flow.every((f) => !f.in_cents && !f.out_cents);

export default function Dashboard() {
  const load = useLoad("/dashboard");
  const toast = useToast();
  const [paying, setPaying] = useState(null);
  const [spending, setSpending] = useState(false);
  const done = (message) => () => {
    setPaying(null);
    setSpending(false);
    load.reload();
    toast(message);
  };
  return (
    <>
      <AnimatedContent as="header" className="page-header">
        <div><h1>Resumo</h1>{load.data && <p>{monthName(load.data.month)}</p>}</div>
        <Button onClick={() => setSpending(true)}>Registrar gasto</Button>
      </AnimatedContent>
      <LoadState load={load}>
        {(data) => (
          <div className="stack">
            {isEmpty(data) && (
              <Panel title="Comece pelo que você já tem">
                <p>Informe seu saldo inicial, registre uma entrada ou adicione um cartão. O resumo se monta a partir daí.</p>
                <div className="card-actions">
                  <Button as={Link} variant="secondary" to="/perfil">Informar saldo inicial</Button>
                  <Button as={Link} variant="secondary" to="/entradas">Registrar entrada</Button>
                  <Button as={Link} variant="secondary" to="/cartoes">Adicionar cartão</Button>
                </div>
              </Panel>
            )}
            <DashboardView data={data} payLabel="Pagar fatura" onPay={setPaying} />
          </div>
        )}
      </LoadState>
      {spending && <Modal title="Registrar gasto" onClose={() => setSpending(false)}><ExpenseForm onDone={done("Gasto registrado")} /></Modal>}
      {paying && <Modal title="Pagar fatura" onClose={() => setPaying(null)}><PaymentForm card={paying.card} debtCents={paying.debt_cents} nextInvoice={paying.next_invoice} onDone={done("Pagamento registrado")} /></Modal>}
    </>
  );
}
