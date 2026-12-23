import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";

/** Carrega um caminho da API. Respostas de pedidos antigos sao descartadas. */
export function useLoad(path) {
  const [state, setState] = useState({ path, data: null, error: null, loading: true });
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((v) => v + 1), []);

  useEffect(() => {
    let current = true;
    setState((s) => (s.path === path ? { ...s, loading: true } : { path, data: null, error: null, loading: true }));
    api.get(path).then(
      (data) => current && setState({ path, data, error: null, loading: false }),
      (error) => current && setState((s) => ({ ...s, error: error.message, loading: false })),
    );
    return () => {
      current = false;
    };
  }, [path, version]);

  // Entre a troca de caminho e a resposta, nada do caminho antigo aparece.
  const visible = state.path === path ? state : { data: null, error: null, loading: true };
  return { ...visible, reload };
}
