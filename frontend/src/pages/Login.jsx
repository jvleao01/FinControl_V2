import { useState } from "react";
import { Link } from "react-router";
import { AnimatedContent, Button, Field } from "../components/ui/index.js";
import { useAuth } from "../context/AuthContext.jsx";
import { useSubmit } from "../lib/useSubmit.js";

export default function Login() {
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const { submit, error, busy } = useSubmit(() => login({ username, password }));
  return (
    <AnimatedContent as="main" className="auth" stagger={0.1}>
      <p className="brand">FinControl</p>
      <form onSubmit={submit}>
        <h1>Entre na sua conta</h1>
        <Field label="Usuário">
          <input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" autoCapitalize="none" required />
        </Field>
        <Field label="Senha">
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
        </Field>
        {error && <p role="alert" className="form-error">{error}</p>}
        <Button type="submit" busy={busy}>Entrar</Button>
        <p>Ainda não tem conta? <Link to="/cadastro">Criar conta</Link></p>
      </form>
    </AnimatedContent>
  );
}
