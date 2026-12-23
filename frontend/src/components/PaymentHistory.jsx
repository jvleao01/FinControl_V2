import { useState } from "react";
import { api } from "../lib/api.js";
import { formatDate } from "../lib/dates.js";
import { formatBRL } from "../lib/money.js";
import { useLoad } from "../lib/useLoad.js";
import { useSubmit } from "../lib/useSubmit.js";
import { Button, LoadState } from "./ui/index.js";

export default function PaymentHistory({ card, onChange }) {
  const load = useLoad(`/cards/${card.id}/payments`);
  const [target, setTarget] = useState(null);
  const { submit, error, busy } = useSubmit(async () => {
    await api.del(`/payments/${target}`);
    setTarget(null);
    load.reload();
    onChange();
  });
  return (
    <LoadState load={load}>
      {(payments) => payments.length === 0 ? <p className="empty">Nenhum pagamento registrado neste cartão.</p> : (
        <>
          <ul className="rows">
            {payments.map((p) => (
              <li key={p.id}>
                <span>{formatDate(p.date)}<small className="muted">{p.mine ? "Pago por você" : `Pago por ${p.payer_name}`}</small></span>
                <strong>{formatBRL(p.amount_cents)}</strong>
                {p.mine && (target === p.id
                  ? <Button variant="danger" busy={busy} onClick={submit}>Confirmar remoção</Button>
                  : <Button variant="quiet" onClick={() => setTarget(p.id)}>Remover</Button>)}
              </li>
            ))}
          </ul>
          {error && <p role="alert" className="form-error">{error}</p>}
        </>
      )}
    </LoadState>
  );
}
