import { useState } from "react";
import { api } from "../lib/api.js";
import { todayISO } from "../lib/dates.js";
import { formatBRL, parseBRL, toInput } from "../lib/money.js";
import { useLoad } from "../lib/useLoad.js";
import { useSubmit } from "../lib/useSubmit.js";
import { INVALID_AMOUNT } from "./messages.js";
import PaymentForm from "./PaymentForm.jsx";
import { Button, Field, LoadState } from "./ui/index.js";

export const KINDS = { salary: "Salário", transfer: "Recebido de alguém", other: "Outra entrada" };

function PayCard({ onDone }) {
  const load = useLoad("/dashboard");
  const [chosen, setChosen] = useState("");
  return (
    <LoadState load={load}>
      {({ cards }) => {
        const owed = cards.filter((c) => c.debt_cents > 0);
        if (owed.length === 0) return <p className="empty">Nenhum cartão tem fatura em aberto.</p>;
        const row = owed.find((c) => String(c.card.id) === chosen) ?? owed[0];
        return (
          <div className="form">
            <Field label="Cartão">
              <select value={row.card.id} onChange={(e) => setChosen(e.target.value)}>
                {owed.map((c) => <option key={c.card.id} value={c.card.id}>{c.card.nickname}, {formatBRL(c.debt_cents)} em aberto</option>)}
              </select>
            </Field>
            <PaymentForm key={row.card.id} card={row.card} debtCents={row.debt_cents} nextInvoice={row.next_invoice} onDone={() => onDone("Pagamento registrado")} />
          </div>
        );
      }}
    </LoadState>
  );
}

function ReceivedForm({ income, onDone }) {
  const [form, setForm] = useState({
    kind: income?.kind ?? "salary", description: income?.description ?? "",
    amount: income ? toInput(income.amount_cents) : "", date: income?.date ?? todayISO(),
  });
  const [amountError, setAmountError] = useState(null);
  const set = (name) => (event) => setForm((f) => ({ ...f, [name]: event.target.value }));
  const { submit, error, busy } = useSubmit(async () => {
    const cents = parseBRL(form.amount);
    setAmountError(cents ? null : INVALID_AMOUNT);
    if (!cents) return;
    const body = { kind: form.kind, description: form.description.trim() || KINDS[form.kind], amount_cents: cents, date: form.date };
    if (income) await api.patch(`/incomes/${income.id}`, body);
    else await api.post("/incomes", body);
    onDone(income ? "Entrada salva" : "Entrada registrada");
  });
  return (
    <form className="form" onSubmit={submit} noValidate>
      <Field label="Origem">
        <select value={form.kind} onChange={set("kind")}>
          {Object.entries(KINDS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </Field>
      <Field label="Descrição" hint="Opcional. Por exemplo, quem enviou."><input value={form.description} onChange={set("description")} maxLength={120} /></Field>
      <div className="form-row">
        <Field label="Valor" error={amountError}><input inputMode="decimal" value={form.amount} onChange={set("amount")} placeholder="0,00" autoComplete="off" /></Field>
        <Field label="Data"><input type="date" max={todayISO()} value={form.date} onChange={set("date")} /></Field>
      </div>
      {error && <p role="alert" className="form-error">{error}</p>}
      <div className="form-actions"><Button type="submit" busy={busy}>{income ? "Salvar entrada" : "Registrar entrada"}</Button></div>
    </form>
  );
}

export default function IncomeForm({ income, onDone }) {
  const [paying, setPaying] = useState(false);
  return (
    <div className="form">
      {!income && (
        <fieldset>
          <legend>O que aconteceu?</legend>
          <div className="segmented">
            <label><input type="radio" name="what" checked={!paying} onChange={() => setPaying(false)} />Dinheiro recebido</label>
            <label><input type="radio" name="what" checked={paying} onChange={() => setPaying(true)} />Pagamento de fatura</label>
          </div>
        </fieldset>
      )}
      {paying ? <PayCard onDone={onDone} /> : <ReceivedForm income={income} onDone={onDone} />}
    </div>
  );
}
