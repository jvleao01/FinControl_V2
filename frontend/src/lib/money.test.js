import { expect, test } from "vitest";
import { formatBRL, parseBRL } from "./money.js";

test.each([
  ["1.234,56", 123456], ["1234,5", 123450], ["R$ 50", 5000], ["1.234", 123400], ["0,05", 5], [" 12 ", 1200],
])("interpreta %s", (text, cents) => expect(parseBRL(text)).toBe(cents));

test.each(["", "abc", "-5", "1,234", "1.23", "12.34,5", "1,2,3"])("recusa %s", (text) =>
  expect(parseBRL(text)).toBeNull());

test("aceita negativo so quando permitido", () =>
  expect(parseBRL("-1.500,00", { negative: true })).toBe(-150000));

test("formata em reais", () => {
  expect(formatBRL(-123456).replace(/\s/g, " ")).toBe("-R$ 1.234,56");
  expect(formatBRL(0).replace(/\s/g, " ")).toBe("R$ 0,00");
});
