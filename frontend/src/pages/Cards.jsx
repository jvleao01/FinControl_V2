import { useState } from "react";
import BankCard from "../components/BankCard.jsx";
import CardForm from "../components/CardForm.jsx";
import PaymentForm from "../components/PaymentForm.jsx";
import PaymentHistory from "../components/PaymentHistory.jsx";
import { AnimatedContent, Button, Confirm, LoadState, Modal, useToast } from "../components/ui/index.js";
import { api } from "../lib/api.js";
import { useLoad } from "../lib/useLoad.js";

export default function Cards() {
  const load = useLoad("/dashboard");
  const toast = useToast();
  const [dialog, setDialog] = useState(null);
  const close = () => setDialog(null);
  const done = (message) => () => {
    close();
    load.reload();
    toast(message);
  };
  const { kind, row } = dialog ?? {};
  return (
    <>
      <AnimatedContent as="header" className="page-header">
        <h1>Cartões</h1>
        <Button onClick={() => setDialog({ kind: "new" })}>Adicionar cartão</Button>
      </AnimatedContent>
      <LoadState load={load}>
        {({ cards }) => cards.length === 0 ? (
          <p className="empty">Adicione um cartão para acompanhar a fatura e registrar compras parceladas.</p>
        ) : (
          <AnimatedContent className="wallet" stagger={0.08}>
            {cards.map((item) => (
              <BankCard key={item.card.id} card={item.card} debtCents={item.debt_cents} nextInvoice={item.next_invoice}>
                <div className="card-actions">
                  <Button variant="secondary" disabled={!item.debt_cents} onClick={() => setDialog({ kind: "pay", row: item })}>Pagar fatura</Button>
                  <Button variant="quiet" onClick={() => setDialog({ kind: "history", row: item })}>Pagamentos</Button>
                  <Button variant="quiet" onClick={() => setDialog({ kind: "edit", row: item })}>Editar</Button>
                  <Button variant="quiet" onClick={() => setDialog({ kind: "delete", row: item })}>Excluir</Button>
                </div>
              </BankCard>
            ))}
          </AnimatedContent>
        )}
      </LoadState>
      {kind === "new" && <Modal title="Adicionar cartão" onClose={close}><CardForm onDone={done("Cartão adicionado")} /></Modal>}
      {kind === "edit" && <Modal title="Editar cartão" onClose={close}><CardForm card={row.card} onDone={done("Cartão salvo")} /></Modal>}
      {kind === "pay" && <Modal title="Pagar fatura" onClose={close}><PaymentForm card={row.card} debtCents={row.debt_cents} nextInvoice={row.next_invoice} onDone={done("Pagamento registrado")} /></Modal>}
      {kind === "history" && <Modal title={`Pagamentos de ${row.card.nickname}`} onClose={close}><PaymentHistory card={row.card} onChange={load.reload} /></Modal>}
      {kind === "delete" && (
        <Confirm title="Excluir cartão" action="Excluir cartão" onClose={close}
          message={`${row.card.nickname} sai da sua lista. Os gastos já registrados continuam no histórico.`}
          onConfirm={async () => {
            await api.del(`/cards/${row.card.id}`);
            done("Cartão excluído")();
          }} />
      )}
    </>
  );
}
