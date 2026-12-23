import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";
import { CATEGORIES, DASHBOARD, EXPENSE } from "../test/data.js";
import { renderApp, stubApi, USER } from "../test/helpers.jsx";
import Partner from "./Partner.jsx";

const linked = {
  "GET /api/auth/me": USER,
  "GET /api/categories": CATEGORIES,
  "GET /api/partner": { partner: { id: 2, display_name: "Bia", has_avatar: false } },
  "GET /api/dashboard": DASHBOARD,
  "GET /api/expenses": { items: [EXPENSE], total_count: 1, total_cents: 2500 },
};

test("sem vinculo oferece gerar e inserir codigo", async () => {
  stubApi({
    "GET /api/auth/me": USER,
    "GET /api/partner": { partner: null },
    "POST /api/partner/invite": { status: 201, body: { code: "ABCDE23456", expires_at: "2026-12-23T12:00:00Z" } },
  });
  renderApp(<Partner />);
  await userEvent.click(await screen.findByRole("button", { name: "Gerar código" }));
  expect(await screen.findByText("ABCDE23456")).toBeInTheDocument();
  expect(screen.getByLabelText("Código do parceiro")).toBeInTheDocument();
});

test("com vinculo mostra os dados sem editar e permite registrar pagamento", async () => {
  const calls = stubApi(linked);
  renderApp(<Partner />);
  expect(await screen.findByText("Uber")).toBeInTheDocument();
  expect(await screen.findByRole("button", { name: "Registrar que paguei" })).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /Editar|Excluir/ })).not.toBeInTheDocument();
  expect(calls.find((c) => c.path === "/api/dashboard").query).toBe("view=partner");
});

test("desfazer o vinculo pede confirmacao", async () => {
  const calls = stubApi({ ...linked, "DELETE /api/partner": { status: 204 } });
  renderApp(<Partner />);
  await userEvent.click(await screen.findByRole("button", { name: "Desfazer vínculo" }));
  expect(calls.some((c) => c.method === "DELETE")).toBe(false);
  await userEvent.click(screen.getByRole("button", { name: "Desfazer agora" }));
  expect(calls.some((c) => c.method === "DELETE")).toBe(true);
});

test("pagamento feito para o parceiro pode ser removido", async () => {
  const payment = { id: 9, card_id: 7, amount_cents: 100, date: "2026-12-20", payer_name: "Ana", mine: true };
  const calls = stubApi({ ...linked, "GET /api/cards/7/payments": [payment], "DELETE /api/payments/9": { status: 204 } });
  renderApp(<Partner />);
  await userEvent.click(await screen.findByRole("button", { name: "Pagamentos" }));
  await userEvent.click(await screen.findByRole("button", { name: "Remover" }));
  await userEvent.click(screen.getByRole("button", { name: "Confirmar remoção" }));
  expect(calls.some((c) => c.method === "DELETE" && c.path === "/api/payments/9")).toBe(true);
});
