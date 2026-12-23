import { useLocation } from "react-router";

/** A chave por rota remonta o bloco e reinicia a animacao de fade. */
export default function PageFade({ children }) {
  const { pathname } = useLocation();
  return <div key={pathname} className="page-fade">{children}</div>;
}
