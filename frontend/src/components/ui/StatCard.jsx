export default function StatCard({ label, value, tone = "neutral", note, children }) {
  return (
    <article className={`stat stat-${tone}`} aria-label={label}>
      <h2>{label}</h2>
      <p className="stat-value">{value}</p>
      {note && <p className="stat-note">{note}</p>}
      {children}
    </article>
  );
}
