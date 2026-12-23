import { NavLink, Outlet } from "react-router";
import { useAuth } from "../context/AuthContext.jsx";
import Avatar from "./Avatar.jsx";
import PageFade from "./PageFade.jsx";

const LINKS = [
  ["/", "Resumo"], ["/gastos", "Gastos"], ["/entradas", "Entradas"], ["/cartoes", "Cartões"], ["/parceiro", "Parceiro"],
];

export default function Layout() {
  const { user, avatarVersion } = useAuth();
  return (
    <div className="shell">
      <a className="skip-link" href="#conteudo">Ir para o conteúdo</a>
      <aside className="sidebar">
        <p className="brand">FinControl</p>
        <nav aria-label="Principal">
          {LINKS.map(([to, label]) => <NavLink key={to} to={to} end={to === "/"}>{label}</NavLink>)}
        </nav>
        <NavLink to="/perfil" className="profile-link" aria-label="Perfil">
          <Avatar person={user} src={`/api/profile/avatar?v=${avatarVersion}`} size={36} />
          <span>{user.display_name}</span>
        </NavLink>
      </aside>
      <main id="conteudo" tabIndex={-1}><PageFade><Outlet /></PageFade></main>
    </div>
  );
}
