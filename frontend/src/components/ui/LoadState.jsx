import Button from "./Button.jsx";

/** Mostra carregamento ou erro; com dados em maos, mostra o conteudo. */
export default function LoadState({ load, children }) {
  if (load.error) {
    return (
      <div className="empty" role="alert">
        <p>{load.error}</p>
        <Button variant="secondary" onClick={load.reload}>Tentar de novo</Button>
      </div>
    );
  }
  if (!load.data) return <p className="empty" aria-busy="true">Carregando...</p>;
  return children(load.data);
}
