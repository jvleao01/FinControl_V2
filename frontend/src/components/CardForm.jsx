import { useEffect, useMemo, useState } from "react";
import { api } from "../lib/api.js";
import { useLoad } from "../lib/useLoad.js";
import { useSubmit } from "../lib/useSubmit.js";
import BankCard from "./BankCard.jsx";
import { Button, Field } from "./ui/index.js";

const keyOf = (bank) => bank.slug ?? `custom:${bank.custom_bank_id}`;

export default function CardForm({ card, onDone }) {
  const banks = useLoad("/banks").data ?? [];
  const [bankKey, setBankKey] = useState("nubank");
  const [own, setOwn] = useState({ name: "", color: "#2f6fd0", logo: null });
  const [form, setForm] = useState({
    nickname: card?.nickname ?? "", tier: card?.tier ?? "standard",
    closing_day: card?.closing_day ?? 1, due_day: card?.due_day ?? 10,
  });
  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));
  const isNew = bankKey === "new";

  const logoPreview = useMemo(() => (own.logo ? URL.createObjectURL(own.logo) : ""), [own.logo]);
  useEffect(() => () => logoPreview && URL.revokeObjectURL(logoPreview), [logoPreview]);

  const chosen = card?.bank ?? (isNew
    ? { name: own.name || "Seu banco", color: own.color, logo_url: logoPreview }
    : banks.find((b) => keyOf(b) === bankKey) ?? { name: "", color: "#2f6fd0", logo_url: "" });

  const { submit, error, busy } = useSubmit(async () => {
    const data = { ...form, closing_day: Number(form.closing_day), due_day: Number(form.due_day) };
    if (card) await api.patch(`/cards/${card.id}`, data);
    else {
      let bank = chosen;
      if (isNew) {
        if (!own.logo) throw new Error("Escolha o arquivo do logo.");
        const body = new FormData();
        body.append("name", own.name);
        body.append("color", own.color);
        body.append("logo", own.logo);
        bank = await api.post("/banks", body);
      }
      await api.post("/cards", { ...data, bank_slug: bank.slug ?? null, custom_bank_id: bank.custom_bank_id ?? null });
    }
    onDone();
  });

  return (
    <form className="form" onSubmit={submit}>
      <div className="card-preview">
        <BankCard card={{ ...form, nickname: form.nickname || "Apelido do cartão", bank: chosen }} debtCents={0} nextInvoice={null} />
      </div>
      {!card && (
        <Field label="Banco">
          <select value={bankKey} onChange={(e) => setBankKey(e.target.value)}>
            {banks.map((b) => <option key={keyOf(b)} value={keyOf(b)}>{b.name}</option>)}
            <option value="new">Outro banco</option>
          </select>
        </Field>
      )}
      {!card && isNew && (
        <div className="form-row">
          <Field label="Nome do banco"><input value={own.name} maxLength={60} required onChange={(e) => setOwn({ ...own, name: e.target.value })} /></Field>
          <Field label="Cor do banco"><input type="color" value={own.color} onChange={(e) => setOwn({ ...own, color: e.target.value })} /></Field>
          <Field label="Logo" hint="PNG, JPEG ou WebP, até 2 MB.">
            <input type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => setOwn({ ...own, logo: e.target.files[0] ?? null })} />
          </Field>
        </div>
      )}
      <Field label="Apelido"><input value={form.nickname} maxLength={60} required onChange={(e) => set("nickname", e.target.value)} /></Field>
      <fieldset>
        <legend>Modelo</legend>
        <div className="segmented">
          {[["standard", "Padrão"], ["black", "Black"]].map(([value, label]) => (
            <label key={value}><input type="radio" name="tier" checked={form.tier === value} onChange={() => set("tier", value)} />{label}</label>
          ))}
        </div>
      </fieldset>
      <div className="form-row">
        <Field label="Dia de fechamento"><input type="number" min={1} max={31} required value={form.closing_day} onChange={(e) => set("closing_day", e.target.value)} /></Field>
        <Field label="Dia de vencimento"><input type="number" min={1} max={31} required value={form.due_day} onChange={(e) => set("due_day", e.target.value)} /></Field>
      </div>
      {error && <p role="alert" className="form-error">{error}</p>}
      <div className="form-actions"><Button type="submit" busy={busy}>{card ? "Salvar cartão" : "Adicionar cartão"}</Button></div>
    </form>
  );
}
