import { useState } from "react";
import { formatDate } from "../lib/dates.js";
import { formatBRL } from "../lib/money.js";
import { readableOn } from "../lib/color.js";

export default function BankCard({ card, debtCents, nextInvoice, children }) {
  const { bank, tier, nickname } = card;
  const [failedLogo, setFailedLogo] = useState(null);
  const showLogo = bank.logo_url && failedLogo !== bank.logo_url;
  const black = tier === "black";
  const style = { "--bank": bank.color, "--ink": black ? "#ffffff" : readableOn(bank.color) };
  return (
    <article className="wallet-item">
      <div className="bank-card" data-tier={tier} style={style}>
        <div className="bank-card-top">
          {showLogo ? (
            <span className="bank-logo" data-on-color={bank.logo_on_color || undefined}>
              <img src={bank.logo_url} alt={bank.name} onError={() => setFailedLogo(bank.logo_url)} />
            </span>
          ) : (
            <strong className="bank-name">{bank.name}</strong>
          )}
          {black && <span className="tier">Black</span>}
        </div>
        <span className="chip" aria-hidden="true" />
        <div className="bank-card-bottom">
          <h3>{nickname}</h3>
          <p>
            <span>Em aberto</span>
            <strong>{formatBRL(debtCents)}</strong>
          </p>
        </div>
      </div>
      <p className="muted">
        {nextInvoice
          ? `Próxima fatura: ${formatBRL(nextInvoice.remaining_cents)}, vence em ${formatDate(nextInvoice.due_date)}`
          : "Nenhuma fatura em aberto"}
      </p>
      {children}
    </article>
  );
}
