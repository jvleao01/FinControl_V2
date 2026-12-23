const BRL = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const PATTERN = /^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}))?$/;

/** Texto em reais para centavos. Devolve null se nao for um valor claro. */
export function parseBRL(text, { negative = false } = {}) {
  let clean = String(text).replace(/R\$/i, "").replace(/\s/g, "");
  const minus = negative && clean.startsWith("-");
  if (minus) clean = clean.slice(1);
  const match = PATTERN.exec(clean);
  if (!match) return null;
  const cents = Number(match[1].replaceAll(".", "")) * 100 + Number((match[2] ?? "").padEnd(2, "0"));
  return minus && cents ? -cents : cents;
}

export const formatBRL = (cents) => BRL.format(cents / 100);

/** Valor para preencher um campo editavel, sem o simbolo. */
export const toInput = (cents) => formatBRL(cents).replace(/R\$\s?/, "");
