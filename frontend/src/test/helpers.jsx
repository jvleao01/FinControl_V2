import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { vi } from "vitest";
import { ToastProvider } from "../components/ui/Toast.jsx";
import { AuthProvider } from "../context/AuthContext.jsx";
import { ThemeProvider } from "../context/ThemeContext.jsx";

export const USER = {
  id: 1, username: "ana", display_name: "Ana", theme: "dark", opening_balance_cents: 0, has_avatar: false,
};

// Simula apenas a rede. Chaves "METODO /caminho"; valor, funcao ou { status, body }.
export function stubApi(routes) {
  const calls = [];
  vi.stubGlobal("fetch", vi.fn(async (url, options = {}) => {
    const method = options.method ?? "GET";
    const [path, query] = url.split("?");
    const body = typeof options.body === "string" ? JSON.parse(options.body) : options.body;
    calls.push({ method, path, query, body });
    let result = routes[`${method} ${path}`];
    if (typeof result === "function") result = await result({ query: new URLSearchParams(query), body });
    if (result === undefined) result = { status: 404, body: { detail: `Sem rota: ${method} ${path}` } };
    const { status = 200, body: payload } = result?.status ? result : { body: result };
    return new Response(status === 204 ? null : JSON.stringify(payload), { status });
  }));
  return calls;
}

export function renderApp(ui, { path = "/" } = {}) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <ThemeProvider><ToastProvider><AuthProvider>{ui}</AuthProvider></ToastProvider></ThemeProvider>
    </MemoryRouter>,
  );
}
