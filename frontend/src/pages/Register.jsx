import { useState } from "react";
import { Link } from "react-router";
import { AnimatedContent, Button, Field } from "../components/ui/index.js";
import { useAuth } from "../context/AuthContext.jsx";
import { useSubmit } from "../lib/useSubmit.js";

export default function Register() {
  const { register } = useAuth();
  const [form, setForm] = useState({ display_name: "", username: "", password: "" });
  const set = (name) => ({ value: form[name], onChange: (e) => setForm({ ...form, [name]: e.target.value }) });
  const { submit, error, busy } = useSubmit(() => register(form));
  return (
    <AnimatedContent as="main" className="auth" stagger={0.1}>
      <p className="brand">FinControl</p>
      <form onSubmit={submit}>
        <h1>Crie sua conta</h1>
        <Field label="Nome"><input {...set("display_name")} autoComplete="name" maxLength={80} required /></Field>
        <Field label="Usuário" hint="De 3 a 40 letras, números, ponto ou hífen, sem espaços.">
          <input {...set("username")} autoComplete="username" autoCapitalize="none" minLength={3} maxLength={40} required />
        </Field>
        <Field label="Senha" hint="Pelo menos 8 caracteres. Guarde bem: ainda não há recuperação de senha.">
          <input type="password" {...set("password")} autoComplete="new-password" minLength={8} maxLength={128} required />
        </Field>
        {error && <p role="alert" className="form-error">{error}</p>}
        <Button type="submit" busy={busy}>Criar conta</Button>
        <p>Já tem conta? <Link to="/entrar">Entrar</Link></p>
      </form>
    </AnimatedContent>
  );
}
