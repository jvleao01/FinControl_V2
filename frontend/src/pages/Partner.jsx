import { useState } from "react";
import Avatar from "../components/Avatar.jsx";
import DashboardView from "../components/DashboardView.jsx";
import ExpenseTable from "../components/ExpenseTable.jsx";
import Pager from "../components/Pager.jsx";
import PaymentForm from "../components/PaymentForm.jsx";
import PaymentHistory from "../components/PaymentHistory.jsx";
import { AnimatedContent, Button, Confirm, Field, LoadState, Modal, Panel, useToast } from "../components/ui/index.js";
import { api } from "../lib/api.js";
import { useLoad } from "../lib/useLoad.js";
import { useSubmit } from "../lib/useSubmit.js";

function Link({ onLinked }) {
  const [invite, setInvite] = useState(null);
  const [code, setCode] = useState("");
  const create = useSubmit(async () => setInvite(await api.post("/partner/invite")));
  const accept = useSubmit(async () => {
    await api.post("/partner/accept", { code });
    onLinked();
  });
  return (
    <>
      <AnimatedContent as="p" className="lead">O vínculo é opcional. Cada um vê os dados do outro, sem editar, e pode registrar que pagou uma fatura do outro.</AnimatedContent>
      <div className="columns">
        <Panel title="Convidar">
          {invite ? (
            <><p className="invite-code">{invite.code}</p><p className="muted">Envie este código ao seu parceiro. Vale até {new Date(invite.expires_at).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" })}.</p></>
          ) : (
            <><p>Gere um código e envie para quem vai dividir as contas com você.</p><div className="card-actions"><Button busy={create.busy} onClick={create.submit}>Gerar código</Button></div></>
          )}
          {create.error && <p role="alert" className="form-error">{create.error}</p>}
        </Panel>
        <Panel title="Recebi um código">
          <form className="form" onSubmit={accept.submit}>
            <Field label="Código do parceiro"><input value={code} onChange={(e) => setCode(e.target.value)} autoComplete="off" autoCapitalize="characters" maxLength={20} required /></Field>
            {accept.error && <p role="alert" className="form-error">{accept.error}</p>}
            <div><Button type="submit" busy={accept.busy}>Vincular</Button></div>
          </form>
        </Panel>
      </div>
    </>
  );
}

function PartnerExpenses() {
  const [page, setPage] = useState(1);
  const load = useLoad(`/expenses?view=partner&page=${page}`);
  return (
    <Panel title="Gastos">
      <LoadState load={load}>
        {(data) => data.items.length === 0 ? <p className="empty">Nenhum gasto registrado.</p> : (
          <><ExpenseTable items={data.items} /><Pager page={page} count={data.total_count} onChange={setPage} /></>
        )}
      </LoadState>
    </Panel>
  );
}

function Linked({ partner, onUnlinked }) {
  const load = useLoad("/dashboard?view=partner");
  const toast = useToast();
  const [paying, setPaying] = useState(null);
  const [history, setHistory] = useState(null);
  const [leaving, setLeaving] = useState(false);
  return (
    <div className="stack">
      <AnimatedContent className="partner-bar">
        <Avatar person={partner} src="/api/partner/avatar" size={44} />
        <p>Você está vendo os dados de <strong>{partner.display_name}</strong></p>
        <Button variant="quiet" onClick={() => setLeaving(true)}>Desfazer vínculo</Button>
      </AnimatedContent>
      <LoadState load={load}>
        {(data) => <DashboardView data={data} payLabel="Registrar que paguei" onPay={setPaying} onHistory={setHistory} />}
      </LoadState>
      <PartnerExpenses />
      {paying && (
        <Modal title={`Pagar fatura de ${partner.display_name}`} onClose={() => setPaying(null)}>
          <p className="muted">O valor sai do seu Disponível e reduz a dívida do cartão.</p>
          <PaymentForm card={paying.card} debtCents={paying.debt_cents} nextInvoice={paying.next_invoice} onDone={() => {
            setPaying(null);
            load.reload();
            toast("Pagamento registrado");
          }} />
        </Modal>
      )}
      {history && (
        <Modal title={`Pagamentos de ${history.card.nickname}`} onClose={() => setHistory(null)}>
          <PaymentHistory card={history.card} onChange={load.reload} />
        </Modal>
      )}
      {leaving && (
        <Confirm title="Desfazer vínculo" action="Desfazer agora" onClose={() => setLeaving(false)}
          message="Vocês deixam de ver os dados um do outro. Os pagamentos já registrados continuam valendo e não poderão mais ser alterados."
          onConfirm={async () => {
            await api.del("/partner");
            onUnlinked();
          }} />
      )}
    </div>
  );
}

export default function Partner() {
  const load = useLoad("/partner");
  return (
    <>
      <AnimatedContent as="header" className="page-header"><h1>Parceiro</h1></AnimatedContent>
      <LoadState load={load}>
        {({ partner }) => partner ? <Linked partner={partner} onUnlinked={load.reload} /> : <Link onLinked={load.reload} />}
      </LoadState>
    </>
  );
}
