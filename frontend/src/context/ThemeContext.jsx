import { createContext, useCallback, useContext, useLayoutEffect, useMemo, useState } from "react";

const ThemeContext = createContext(null);
const KEY = "fincontrol-theme";

export function ThemeProvider({ children }) {
  const [theme, setThemeState] = useState(() => (localStorage.getItem(KEY) === "light" ? "light" : "dark"));
  useLayoutEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);
  const setTheme = useCallback((next) => {
    localStorage.setItem(KEY, next);
    setThemeState(next);
  }, []);
  const value = useMemo(() => ({ theme, setTheme }), [theme, setTheme]);
  return <ThemeContext value={value}>{children}</ThemeContext>;
}

export const useTheme = () => useContext(ThemeContext);
