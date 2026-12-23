import { useState } from "react";
import { api } from "../lib/api.js";
import { todayISO } from "../lib/dates.js";
import { formatBRL, parseBRL } from "../lib/money.js";
import { useSubmit } from "../lib/useSubmit.js";
import { Button, Field } from "./ui/index.js";
import { INVALID_AMOUNT } from "./messages.js";

export default function PaymentForm({ card, debtCents, onDone }) {
  const [full, setFull] = useState(true);
  const [amount, setAmount] = useState("");
  const [date, setDate] = useState(todayISO());
  const [amountError, setAmountError] = useState(null);
  const { submit, error, busy } = useSubmit(async () => {
    const cents = full ? debtCents : parseBRL(amount);
    if (!cents) {
      setAmountError(INVALID_AMOUNT);
      return;
    }
    setAmountError(null);
    await api.post(`/cards/${card.id}/payments`, { amount_cents: cents, date });
    onDone();
  });
  return (
    <form className="form" onSubmit={submit} noValidate>
      <fieldset>
        <legend>Quanto você pagou no cartão {card.nickname}?</legend>
        <div className="segmented">
          <label><input type="radio" name="full" checked={full} onChange={() => setFull(true)} />Tudo: {formatBRL(debtCents)}</label>
          <label><input type="radio" name="full" checked={!full} onChange={() => setFull(false)} />Outro valor</label>
        </div>
      </fieldset>
      <div className="form-row">
        {!full && (
          <Field label="Valor" error={amountError}>
            <input inputMode="decimal" value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="0,00" />
          </Field>
        )}
        <Field label="Data"><input type="date" max={todayISO()} value={date} onChange={(e) => setDate(e.target.value)} /></Field>
      </div>
      <p className="field-hint">Vale para pagar ou antecipar. A fatura mais antiga é quitada primeiro.</p>
      {error && <p role="alert" className="form-error">{error}</p>}
      <div className="form-actions"><Button type="submit" busy={busy}>Registrar pagamento</Button></div>
    </form>
  );
}
