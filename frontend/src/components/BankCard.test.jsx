import { fireEvent, render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { CARD } from "../test/data.js";
import BankCard from "./BankCard.jsx";

const show = (changes = {}) =>
  render(<BankCard card={{ ...CARD, ...changes }} debtCents={123456} nextInvoice={null} />).container.firstChild;

test("cada modelo tem visual proprio", () => {
  expect(show().querySelector("[data-tier]")).toHaveAttribute("data-tier", "standard");
  expect(show({ tier: "black" }).querySelector("[data-tier]")).toHaveAttribute("data-tier", "black");
});

test("mostra a divida em reais", () => {
  show();
  expect(screen.getByText(/R\$\s1\.234,56/)).toBeInTheDocument();
});

test("logo com erro da lugar ao nome do banco", () => {
  show();
  fireEvent.error(screen.getByAltText("Inter"));
  expect(screen.queryByAltText("Inter")).not.toBeInTheDocument();
  expect(screen.getByText("Inter")).toBeInTheDocument();
});
