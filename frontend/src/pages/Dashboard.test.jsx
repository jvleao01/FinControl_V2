import { screen, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { CATEGORIES, DASHBOARD, EMPTY_DASHBOARD } from "../test/data.js";
import { renderApp, stubApi, USER } from "../test/helpers.jsx";
import Dashboard from "./Dashboard.jsx";

function open(data) {
  stubApi({ "GET /api/auth/me": USER, "GET /api/categories": CATEGORIES, "GET /api/dashboard": data });
  renderApp(<Dashboard />);
}
const stat = async (name) => within(await screen.findByRole("article", { name }));

test("mostra os tres cards principais", async () => {
  open(DASHBOARD);
  expect((await stat("Gasto no mês")).getByText(/R\$\s1\.300,00/)).toBeInTheDocument();
  expect((await stat("Gasto no mês")).getByText("30% a mais que em novembro")).toBeInTheDocument();
  expect((await stat("Disponível")).getByText(/R\$\s2\.200,00/)).toBeInTheDocument();
  expect((await stat("Total")).getByText(/R\$\s1\.700,00/)).toBeInTheDocument();
  expect((await stat("Total")).getByText("Disponível menos faturas em aberto")).toBeInTheDocument();
});

test("total negativo avisa que a divida e maior", async () => {
  open({ ...DASHBOARD, total_cents: -100 });
  expect((await stat("Total")).getByText("Você deve mais do que tem disponível")).toBeInTheDocument();
});

test("conta vazia orienta o primeiro lancamento e nao mostra porcentagem", async () => {
  open(EMPTY_DASHBOARD);
  expect(await screen.findByRole("link", { name: "Registrar entrada" })).toBeInTheDocument();
  expect(screen.queryByText(/%/)).not.toBeInTheDocument();
});
