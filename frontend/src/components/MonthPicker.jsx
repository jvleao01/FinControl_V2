import { monthName, todayISO } from "../lib/dates.js";
import { Button } from "./ui/index.js";

function shift(month, step) {
  const [year, number] = month.split("-").map(Number);
  const index = year * 12 + number - 1 + step;
  return `${Math.floor(index / 12)}-${String((index % 12) + 1).padStart(2, "0")}`;
}

/** Mes "AAAA-MM"; vazio mostra todos. */
export default function MonthPicker({ month, onChange }) {
  const current = todayISO().slice(0, 7);
  if (!month) {
    return <div className="month-picker"><strong>Todos os meses</strong><Button variant="quiet" onClick={() => onChange(current)}>Ver por mês</Button></div>;
  }
  return (
    <div className="month-picker">
      <Button variant="quiet" onClick={() => onChange(shift(month, -1))}>Anterior</Button>
      <strong aria-live="polite">{monthName(month)}</strong>
      <Button variant="quiet" onClick={() => onChange(shift(month, 1))}>Próximo</Button>
      <Button variant="quiet" onClick={() => onChange("")}>Ver todos</Button>
    </div>
  );
}
