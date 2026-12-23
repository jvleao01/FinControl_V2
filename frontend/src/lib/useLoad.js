import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";

/** Carrega um caminho da API. Respostas de pedidos antigos sao descartadas. */
export function useLoad(path) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((v) => v + 1), []);

  useEffect(() => {
    let current = true;
    setState((s) => ({ ...s, loading: true }));
    api.get(path).then(
      (data) => current && setState({ data, error: null, loading: false }),
      (error) => current && setState((s) => ({ ...s, error: error.message, loading: false })),
    );
    return () => {
      current = false;
    };
  }, [path, version]);

  return { ...state, reload };
}
