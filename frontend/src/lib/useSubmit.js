import { useRef, useState } from "react";

/** Executa um envio por vez e guarda a mensagem de erro para exibir no formulario. */
export function useSubmit(action) {
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const running = useRef(false);

  async function submit(event) {
    event?.preventDefault();
    if (running.current) return;
    running.current = true;
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (failure) {
      setError(failure.message);
    } finally {
      running.current = false;
      setBusy(false);
    }
  }

  return { submit, error, busy };
}
