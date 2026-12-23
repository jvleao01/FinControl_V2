export default function Button({ variant = "primary", busy = false, disabled, className = "", children, ...props }) {
  return (
    <button type="button" className={`button button-${variant} ${className}`} disabled={disabled || busy} aria-busy={busy} {...props}>
      {children}
    </button>
  );
}
