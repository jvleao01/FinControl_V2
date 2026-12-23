import { useEffect, useState } from "react";
import { api, withQuery } from "../lib/api.js";
import { todayISO } from "../lib/dates.js";
import { parseBRL, toInput } from "../lib/money.js";
import { useCategories } from "../lib/useCategories.js";
import { useLoad } from "../lib/useLoad.js";
import { useSubmit } from "../lib/useSubmit.js";
import { INVALID_AMOUNT } from "./messages.js";
import { Button, Field } from "./ui/index.js";

const plain = (text) => text.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase().split(/\s+/).filter(Boolean).join(" ");

const INSTALLMENTS = Array.from({ length: 48 }, (_, i) => i + 1);

/** Procura a regra do nome digitado. status: idle, checking, none, found. */
function useRule(name) {
  const [rule, setRule] = useState({ name: "", status: "idle", category: null });
  useEffect(() => {
    if (!name) return undefined;
    let current = true;
    const timer = setTimeout(() => {
      api.get(withQuery("/category-rules/match", { name })).then(
        ({ category }) => current && setRule({ name, status: category ? "found" : "none", category }),
        () => current && setRule({ name, status: "idle", category: null }),
      );
    }, 250);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [name]);
  return rule.name === name ? rule : { name, status: name ? "checking" : "idle", category: null };
}

export default function ExpenseForm({ expense, onDone }) {
  const { list: categories } = useCategories();
  const activeCards = useLoad("/cards").data ?? [];
  const [form, setForm] = useState({
    description: expense?.description ?? "",
    amount: expense ? toInput(expense.amount_cents) : "",
    date: expense?.date ?? todayISO(),
    card: expense?.card ? String(expense.card.id) : "",
    category: expense?.category ?? "",
    installments: "1",
  });
  const [errors, setErrors] = useState({});
  const set = (name) => (event) => setForm((f) => ({ ...f, [name]: event.target.value }));
  const name = form.description.trim();
  const rule = useRule(name);
  // Ao editar sem trocar o nome, o tipo do historico nao muda, mesmo que a regra tenha mudado.
  const kept = Boolean(expense) && plain(name) === plain(expense.description);
  const ruled = !kept && rule.status === "found";
  // Compra parcelada: so descricao e tipo podem mudar.
  const locked = expense?.installment_count > 1;
  const cards = expense?.card && !activeCards.some((c) => c.id === expense.card.id)
    ? [{ id: expense.card.id, nickname: expense.card.nickname, bank: { name: expense.card.bank_name } }, ...activeCards]
    : activeCards;

  const { submit, error, busy } = useSubmit(async () => {
    const cents = parseBRL(form.amount);
    const found = {
      description: name ? null : "Diga onde ou com o que você gastou.",
      amount: cents ? null : INVALID_AMOUNT,
      category: !kept && rule.status === "none" && !form.category ? "Escolha o tipo de gasto." : null,
    };
    setErrors(found);
    if (Object.values(found).some(Boolean)) return;
    const category = (ruled ? rule.category : form.category) || null;
    const card_id = form.card ? Number(form.card) : null;
    if (expense) {
      const body = { description: name, ...(!kept && category && { category }) };
      if (!locked) Object.assign(body, { amount_cents: cents, date: form.date, card_id });
      await api.patch(`/expenses/${expense.id}`, body);
    } else {
      await api.post("/expenses", {
        description: name, amount_cents: cents, date: form.date, card_id, category,
        installments: card_id ? Number(form.installments) : 1,
      });
    }
    onDone();
  });

  let hint;
  if (kept) hint = "Tipo mantido como foi registrado";
  else if (ruled) hint = `Definido pela regra de ${name.toLowerCase()}`;
  else if (rule.status === "none") hint = `O tipo de ${name} será lembrado nas próximas vezes.`;

  return (
    <form className="form" onSubmit={submit} noValidate>
      <Field label="Descrição" error={errors.description}>
        <input value={form.description} onChange={set("description")} maxLength={120} autoComplete="off" />
      </Field>
      <Field label="Tipo de gasto" hint={hint} error={ruled ? null : errors.category}>
        <select value={kept ? expense.category : ruled ? rule.category : form.category} onChange={set("category")} disabled={kept || ruled}>
          <option value="">Escolha</option>
          {categories.map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
        </select>
      </Field>
      <div className="form-row">
        <Field label="Valor" error={errors.amount} hint={form.card && Number(form.installments) > 1 ? "Valor total da compra." : null}>
          <input inputMode="decimal" value={form.amount} onChange={set("amount")} placeholder="0,00" disabled={locked} autoComplete="off" />
        </Field>
        <Field label="Data"><input type="date" max={locked ? undefined : todayISO()} value={form.date} onChange={set("date")} disabled={locked} /></Field>
      </div>
      <div className="form-row">
        <Field label="Pago com">
          <select value={form.card} onChange={set("card")} disabled={locked}>
            <option value="">Pix</option>
            {cards.map((c) => <option key={c.id} value={c.id}>{c.nickname} ({c.bank.name})</option>)}
          </select>
        </Field>
        {form.card && !expense && (
          <Field label="Parcelas">
            <select value={form.installments} onChange={set("installments")}>
              {INSTALLMENTS.map((n) => <option key={n} value={n}>{n === 1 ? "À vista" : `${n} vezes`}</option>)}
            </select>
          </Field>
        )}
      </div>
      {locked && <p className="field-hint">Compra parcelada: a mudança vale para todas as parcelas. Para mudar valor, data ou cartão, exclua e lance de novo.</p>}
      {error && <p role="alert" className="form-error">{error}</p>}
      <div className="form-actions"><Button type="submit" busy={busy}>{expense ? "Salvar gasto" : "Registrar gasto"}</Button></div>
    </form>
  );
}
