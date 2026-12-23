import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";
import App from "./App.jsx";
import { renderApp, stubApi, USER } from "./test/helpers.jsx";

const NO_SESSION = { status: 401, body: { detail: "Entre na sua conta para continuar." } };

test("sem sessao, a raiz mostra o formulario de entrada", async () => {
  stubApi({ "GET /api/auth/me": NO_SESSION });
  renderApp(<App />);
  expect(await screen.findByRole("button", { name: "Entrar" })).toBeInTheDocument();
});

test("senha errada mostra a mensagem do servidor", async () => {
  stubApi({
    "GET /api/auth/me": NO_SESSION,
    "POST /api/auth/login": { status: 401, body: { detail: "Usuário ou senha incorretos." } },
  });
  renderApp(<App />, { path: "/entrar" });
  await userEvent.type(await screen.findByLabelText("Usuário"), "ana");
  await userEvent.type(screen.getByLabelText("Senha"), "errada123");
  await userEvent.click(screen.getByRole("button", { name: "Entrar" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Usuário ou senha incorretos.");
});

test("sessao expirada volta para a entrada", async () => {
  stubApi({ "GET /api/auth/me": USER, "GET /api/partner": NO_SESSION });
  renderApp(<App />, { path: "/parceiro" });
  expect(await screen.findByRole("button", { name: "Entrar" })).toBeInTheDocument();
});

test("tema do usuario e aplicado", async () => {
  stubApi({ "GET /api/auth/me": { ...USER, theme: "light" }, "GET /api/partner": { partner: null } });
  renderApp(<App />, { path: "/parceiro" });
  await screen.findByRole("heading", { name: "Parceiro" });
  expect(document.documentElement.dataset.theme).toBe("light");
});
