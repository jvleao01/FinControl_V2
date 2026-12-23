/** Icones do menu: traco unico, na cor do texto. */
const icon = (paths) => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {paths}
  </svg>
);

export const SummaryIcon = icon(<><path d="M4 20h16" /><path d="M7 16v-4" /><path d="M12 16V5" /><path d="M17 16V9" /></>);
export const ExpenseIcon = icon(<><path d="M6 3h12v18l-3-2-3 2-3-2-3 2z" /><path d="M9.5 8h5" /><path d="M9.5 12h5" /></>);
export const IncomeIcon = icon(<><path d="M12 4v11" /><path d="m7.5 10.5 4.5 4.5 4.5-4.5" /><path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" /></>);
export const CardIcon = icon(<><rect x="3" y="5" width="18" height="14" rx="2.5" /><path d="M3 10h18" /><path d="M7 15h3" /></>);
export const PartnerIcon = icon(<><circle cx="9" cy="8" r="3.5" /><path d="M3 20c0-3.5 2.5-6 6-6s6 2.5 6 6" /><path d="M16 4.8a3.5 3.5 0 0 1 0 6.4" /><path d="M18 14.6c1.9.9 3 2.8 3 5.4" /></>);
