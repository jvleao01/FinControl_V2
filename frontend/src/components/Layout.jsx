import { Link, Outlet, useLocation } from "react-router";
import { useAuth } from "../context/AuthContext.jsx";
import Avatar from "./Avatar.jsx";
import { CardIcon, ExpenseIcon, IncomeIcon, PartnerIcon, SummaryIcon } from "./NavIcons.jsx";
import PageFade from "./PageFade.jsx";
import PillNav from "./PillNav.jsx";

const LINKS = [
  ["/", "Resumo", SummaryIcon], ["/gastos", "Gastos", ExpenseIcon], ["/entradas", "Entradas", IncomeIcon],
  ["/cartoes", "Cartões", CardIcon], ["/parceiro", "Parceiro", PartnerIcon],
];

/** O PillNav entrega href, e o Link do roteador espera to. */
const RouterLink = ({ href, ...props }) => <Link to={href} {...props} />;

export default function Layout() {
  const { user, avatarVersion } = useAuth();
  const { pathname } = useLocation();
  const avatar = <Avatar person={user} src={`/api/profile/avatar?v=${avatarVersion}`} size="var(--pn-avatar)" />;
  const items = [...LINKS, ["/perfil", "Perfil", avatar]].map(([href, label, icon]) => ({ href, label, icon, ariaLabel: label }));
  return (
    <div className="shell">
      <a className="skip-link" href="#conteudo">Ir para o conteúdo</a>
      <header className="topbar">
        <p className="brand">FinControl</p>
        <div className="topbar-nav">
          <PillNav items={items} activeHref={pathname} linkComponent={RouterLink} itemStyle="plain" hoverEffect="glide" indicator="pill" />
        </div>
      </header>
      <main id="conteudo" tabIndex={-1}><PageFade><Outlet /></PageFade></main>
    </div>
  );
}
