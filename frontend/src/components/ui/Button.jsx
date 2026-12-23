import SpecularButton from "./SpecularButton.jsx";

// A luz e desenhada em canvas, que nao le variaveis CSS: lineColor e baseColor precisam ser cores literais.
const LOOKS = {
  primary: { tint: "var(--accent-strong)", tintOpacity: 0.8, textColor: "var(--on-accent)", lineColor: "#a9ccff", baseColor: "#2f62ad", idleIntensity: 0.35 },
  secondary: { tint: "var(--accent)", tintOpacity: 0.05, textColor: "var(--text)", lineColor: "#a9ccff", baseColor: "#2f62ad", idleIntensity: 0.2 },
  danger: { tint: "var(--expense)", tintOpacity: 0.07, textColor: "var(--expense)", lineColor: "#ffc2bd", baseColor: "#b0504a", idleIntensity: 0.2 },
};

/** "quiet" e so texto: aparece em cada linha das tabelas e fica sem o efeito de luz. */
export default function Button({ variant = "primary", busy = false, disabled, className = "", children, ...props }) {
  const shared = { disabled: disabled || busy, "aria-busy": busy, ...props };
  if (variant === "quiet") {
    return <button type="button" className={`button button-quiet ${className}`} {...shared}>{children}</button>;
  }
  return (
    <SpecularButton size="md" radius={10} proximity={160} className={className} {...LOOKS[variant]} {...shared}>
      {children}
    </SpecularButton>
  );
}
