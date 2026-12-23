import { Button } from "./ui/index.js";

const PAGE_SIZE = 50;

export default function Pager({ page, count, onChange }) {
  const pages = Math.ceil(count / PAGE_SIZE);
  if (pages <= 1) return null;
  return (
    <nav className="pager" aria-label="Páginas">
      <Button variant="secondary" disabled={page === 1} onClick={() => onChange(page - 1)}>Anterior</Button>
      <span>Página {page} de {pages}</span>
      <Button variant="secondary" disabled={page >= pages} onClick={() => onChange(page + 1)}>Próxima</Button>
    </nav>
  );
}
