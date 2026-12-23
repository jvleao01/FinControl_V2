import { useState } from "react";
import Avatar from "../components/Avatar.jsx";
import CategoryRules from "../components/CategoryRules.jsx";
import { Button, Field, Panel, useToast } from "../components/ui/index.js";
import { useAuth } from "../context/AuthContext.jsx";
import { useTheme } from "../context/ThemeContext.jsx";
import { api } from "../lib/api.js";
import { parseBRL, toInput } from "../lib/money.js";
import { useSubmit } from "../lib/useSubmit.js";

export default function Profile() {
  const { user, refresh, logout, avatarVersion } = useAuth();
  const { theme, setTheme } = useTheme();
  const toast = useToast();
  const [name, setName] = useState(user.display_name);
  const [balance, setBalance] = useState(toInput(user.opening_balance_cents));
  const [balanceError, setBalanceError] = useState(null);

  const save = useSubmit(async () => {
    const cents = parseBRL(balance, { negative: true });
    setBalanceError(cents === null ? "Digite um valor como 1.234,56 ou -50,00." : null);
    if (cents === null) return;
    await api.patch("/profile", { display_name: name, opening_balance_cents: cents });
    await refresh();
    toast("Perfil salvo");
  });
  const [photoError, setPhotoError] = useState(null);

  async function changePhoto(file) {
    if (!file) return;
    setPhotoError(null);
    const body = new FormData();
    body.append("file", file);
    try {
      await api.put("/profile/avatar", body);
      await refresh();
      toast("Foto atualizada");
    } catch (error) {
      setPhotoError(error.message);
    }
  }

  async function removePhoto() {
    try {
      await api.del("/profile/avatar");
      await refresh();
    } catch (error) {
      setPhotoError(error.message);
    }
  }

  async function changeTheme(next) {
    const previous = theme;
    setTheme(next);
    try {
      await api.patch("/profile", { theme: next });
    } catch (error) {
      setTheme(previous);
      toast(error.message);
    }
  }

  async function leave() {
    try {
      await logout();
    } catch (error) {
      toast(error.message);
    }
  }

  return (
    <>
      <header className="page-header"><h1>Perfil</h1><Button variant="secondary" onClick={leave}>Sair</Button></header>
      <div className="columns">
        <div className="stack">
          <Panel title="Seus dados">
            <div className="photo-row">
              <Avatar person={user} src={`/api/profile/avatar?v=${avatarVersion}`} size={72} />
              <Field label="Foto de perfil" hint="PNG, JPEG ou WebP, até 2 MB." error={photoError}>
                <input type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => {
                  changePhoto(e.target.files[0]);
                  e.target.value = "";
                }} />
              </Field>
              {user.has_avatar && <Button variant="quiet" onClick={removePhoto}>Remover foto</Button>}
            </div>
            <form className="form" onSubmit={save.submit}>
              <Field label="Nome"><input value={name} onChange={(e) => setName(e.target.value)} maxLength={80} required /></Field>
              <Field label="Saldo inicial" error={balanceError} hint="Quanto você tinha, na conta e guardado, antes do primeiro lançamento.">
                <input inputMode="text" value={balance} onChange={(e) => setBalance(e.target.value)} />
              </Field>
              {save.error && <p role="alert" className="form-error">{save.error}</p>}
              <div className="form-actions"><Button type="submit" busy={save.busy}>Salvar perfil</Button></div>
            </form>
          </Panel>
          <Panel title="Aparência">
            <fieldset>
              <legend>Tema</legend>
              <div className="segmented">
                {[["dark", "Escuro"], ["light", "Claro"]].map(([value, label]) => (
                  <label key={value}><input type="radio" name="theme" checked={theme === value} onChange={() => changeTheme(value)} />{label}</label>
                ))}
              </div>
            </fieldset>
          </Panel>
        </div>
        <Panel title="Tipos automáticos">
          <p className="muted">Mudar uma regra vale para os próximos gastos com aquele nome.</p>
          <CategoryRules />
        </Panel>
      </div>
    </>
  );
}
