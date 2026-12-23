import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";
import { CARD, CATEGORIES, EXPENSE } from "../test/data.js";
import { renderApp, stubApi, USER } from "../test/helpers.jsx";
import ExpenseForm from "./ExpenseForm.jsx";

const base = { "GET /api/auth/me": USER, "GET /api/categories": CATEGORIES, "GET /api/cards": [CARD] };
const match = ({ query }) => ({ category: query.get("name").toLowerCase() === "uber" ? "transporte" : null });

function open(routes = {}) {
  const calls = stubApi({ ...base, "GET /api/category-rules/match": match, "POST /api/expenses": { status: 201, body: [] }, ...routes });
  const onDone = vi.fn();
  renderApp(<ExpenseForm onDone={onDone} />);
  return { calls, onDone, posts: () => calls.filter((c) => c.method === "POST") };
}

test("uber seleciona transporte e trava o tipo", async () => {
  open();
  await userEvent.type(screen.getByLabelText("Descrição"), "uber");
  expect(await screen.findByText("Definido pela regra de uber")).toBeInTheDocument();
  expect(screen.getByLabelText("Tipo de gasto")).toHaveValue("transporte");
  expect(screen.getByLabelText("Tipo de gasto")).toBeDisabled();
});

test("nome novo exige tipo", async () => {
  const { posts } = open();
  await userEvent.type(screen.getByLabelText("Descrição"), "cinema");
  await userEvent.type(screen.getByLabelText("Valor"), "30");
  await waitFor(() => expect(screen.getByText(/lembrado nas próximas/)).toBeInTheDocument());
  await userEvent.click(screen.getByRole("button", { name: "Registrar gasto" }));
  expect(await screen.findByText("Escolha o tipo de gasto.")).toBeInTheDocument();
  expect(posts()).toEqual([]);
});

test("valor invalido nao e enviado", async () => {
  const { posts } = open();
  await userEvent.type(screen.getByLabelText("Descrição"), "uber");
  await userEvent.type(screen.getByLabelText("Valor"), "1,234");
  await userEvent.click(screen.getByRole("button", { name: "Registrar gasto" }));
  expect(await screen.findByText(/Digite um valor como 1.234,56/)).toBeInTheDocument();
  expect(posts()).toEqual([]);
});

test("parcelas so aparecem no cartao e o envio vai em centavos", async () => {
  const { posts, onDone } = open();
  expect(screen.queryByLabelText("Parcelas")).not.toBeInTheDocument();
  await userEvent.type(screen.getByLabelText("Descrição"), "uber");
  await userEvent.type(screen.getByLabelText("Valor"), "1.234,56");
  await userEvent.selectOptions(screen.getByLabelText("Pago com"), await screen.findByRole("option", { name: /Dia a dia/ }));
  await userEvent.selectOptions(screen.getByLabelText("Parcelas"), "3");
  await screen.findByText("Definido pela regra de uber");
  await userEvent.click(screen.getByRole("button", { name: "Registrar gasto" }));
  await waitFor(() => expect(onDone).toHaveBeenCalled());
  expect(posts()[0].body).toMatchObject({ amount_cents: 123456, card_id: 7, installments: 3, category: "transporte" });
});

test("resposta atrasada de um nome anterior e ignorada", async () => {
  let releaseUber;
  open({
    "GET /api/category-rules/match": ({ query }) =>
      query.get("name") === "uber"
        ? new Promise((resolve) => { releaseUber = () => resolve({ category: "transporte" }); })
        : { category: null },
  });
  await userEvent.type(screen.getByLabelText("Descrição"), "uber");
  await waitFor(() => expect(releaseUber).toBeDefined());
  await userEvent.type(screen.getByLabelText("Descrição"), " eats");
  await screen.findByText(/lembrado nas próximas/);
  releaseUber();
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(screen.getByLabelText("Tipo de gasto")).toBeEnabled();
  expect(screen.getByLabelText("Tipo de gasto")).toHaveValue("");
});

test("editar so o valor mantem o tipo original", async () => {
  const calls = stubApi({ ...base, "GET /api/category-rules/match": { category: "transporte" }, "PATCH /api/expenses/3": {} });
  const onDone = vi.fn();
  renderApp(<ExpenseForm expense={{ ...EXPENSE, category: "lazer" }} onDone={onDone} />);
  expect(await screen.findByText("Tipo mantido como foi registrado")).toBeInTheDocument();
  await screen.findByRole("option", { name: "Lazer" });
  expect(screen.getByLabelText("Tipo de gasto")).toHaveValue("lazer");
  await userEvent.click(screen.getByRole("button", { name: "Salvar gasto" }));
  await waitFor(() => expect(onDone).toHaveBeenCalled());
  expect(calls.find((c) => c.method === "PATCH").body).not.toHaveProperty("category");
});
