export const INTER = { slug: "inter", custom_bank_id: null, name: "Inter", color: "#EA7100", logo_url: "/banks/inter.svg", logo_on_color: false };
export const CARD = { id: 7, nickname: "Dia a dia", tier: "standard", closing_day: 10, due_day: 17, bank: INTER };
export const CATEGORIES = [{ slug: "transporte", name: "Transporte" }, { slug: "lazer", name: "Lazer" }];
export const DASHBOARD = {
  month: "2026-12", spent_cents: 130000, previous_spent_cents: 100000, available_cents: 220000,
  open_invoices_cents: 50000, total_cents: 170000, saved_cents: 220000,
  cards: [{ card: CARD, debt_cents: 50000, next_invoice: { closing_date: "2027-01-10", due_date: "2027-01-17", remaining_cents: 50000 } }],
  flow: ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"].map((month) => ({ month, in_cents: 300000, out_cents: 80000 })),
  by_category: [{ category: "transporte", amount_cents: 130000 }],
  upcoming: [{ card_id: 7, due_date: "2027-01-17", remaining_cents: 50000 }],
};
export const EMPTY_DASHBOARD = {
  ...DASHBOARD, spent_cents: 0, previous_spent_cents: 0, available_cents: 0, open_invoices_cents: 0, total_cents: 0,
  saved_cents: 0, cards: [], by_category: [], upcoming: [], flow: DASHBOARD.flow.map((f) => ({ ...f, in_cents: 0, out_cents: 0 })),
};
export const EXPENSE = {
  id: 3, description: "Uber", category: "transporte", amount_cents: 2500, date: "2026-12-20", card: null,
  installment_number: 1, installment_count: 1,
};
