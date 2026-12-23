import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";
import { CARD } from "../test/data.js";
import { renderApp, stubApi, USER } from "../test/helpers.jsx";
import PaymentForm from "./PaymentForm.jsx";

test("em compra parcelada sugere so a proxima fatura", async () => {
  const calls = stubApi({ "GET /api/auth/me": USER, "POST /api/cards/7/payments": { status: 201, body: {} } });
  const onDone = vi.fn();
  renderApp(<PaymentForm card={CARD} debtCents={120000} nextInvoice={{ remaining_cents: 10000 }} onDone={onDone} />);
  expect(screen.getByLabelText(/Próxima fatura: R\$\s100,00/)).toBeChecked();
  expect(screen.getByLabelText(/Tudo.*R\$\s1\.200,00/)).not.toBeChecked();
  await userEvent.click(screen.getByRole("button", { name: "Registrar pagamento" }));
  await waitFor(() => expect(onDone).toHaveBeenCalled());
  expect(calls.find((c) => c.method === "POST").body.amount_cents).toBe(10000);
});
