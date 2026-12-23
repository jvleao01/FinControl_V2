import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, setUnauthorizedHandler } from "../lib/api.js";
import { useTheme } from "./ThemeContext.jsx";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const { setTheme } = useTheme();
  // undefined: ainda verificando; null: sem sessao.
  const [user, setUser] = useState(undefined);
  const [error, setError] = useState(null);
  // Muda a cada atualizacao para o navegador buscar a foto nova.
  const [avatarVersion, setAvatarVersion] = useState(0);

  const accept = useCallback((next) => {
    setUser(next);
    setTheme(next.theme);
    setAvatarVersion(Date.now());
  }, [setTheme]);

  const refresh = useCallback(async () => {
    setError(null);
    try {
      accept(await api.get("/auth/me"));
    } catch (failure) {
      if (failure.status !== 401) setError(failure.message);
    }
  }, [accept]);

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null));
    refresh();
  }, [refresh]);

  const value = useMemo(() => ({
    user, error, refresh, avatarVersion,
    login: async (body) => accept(await api.post("/auth/login", body)),
    register: async (body) => accept(await api.post("/auth/register", body)),
    logout: async () => {
      await api.post("/auth/logout");
      setUser(null);
    },
  }), [user, error, refresh, accept, avatarVersion]);

  return <AuthContext value={value}>{children}</AuthContext>;
}

export const useAuth = () => useContext(AuthContext);
