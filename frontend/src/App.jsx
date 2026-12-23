import { lazy, Suspense } from "react";
import { Navigate, Outlet, Route, Routes } from "react-router";
import Layout from "./components/Layout.jsx";
import { Button } from "./components/ui/index.js";
import { useAuth } from "./context/AuthContext.jsx";
import Cards from "./pages/Cards.jsx";
import Expenses from "./pages/Expenses.jsx";
import Incomes from "./pages/Incomes.jsx";
import Login from "./pages/Login.jsx";
import Profile from "./pages/Profile.jsx";
import Register from "./pages/Register.jsx";

// Separadas para a tela de entrada carregar menos codigo.
const Dashboard = lazy(() => import("./pages/Dashboard.jsx"));
const Partner = lazy(() => import("./pages/Partner.jsx"));

function Private() {
  const { user } = useAuth();
  if (!user) return <Navigate to="/entrar" replace />;
  return <Layout />;
}

function Public() {
  const { user } = useAuth();
  return user ? <Navigate to="/" replace /> : <Outlet />;
}

const later = (page) => <Suspense fallback={<p className="empty" aria-busy="true">Carregando...</p>}>{page}</Suspense>;

export default function App() {
  const { user, error, refresh } = useAuth();
  if (user === undefined) {
    return (
      <main className="auth">
        <p className="brand">FinControl</p>
        {error ? (
          <div role="alert"><p>{error}</p><Button onClick={refresh}>Tentar de novo</Button></div>
        ) : (
          <p aria-busy="true">Abrindo sua conta. O primeiro acesso do dia pode levar até um minuto.</p>
        )}
      </main>
    );
  }
  return (
    <Routes>
      <Route element={<Public />}>
        <Route path="/entrar" element={<Login />} />
        <Route path="/cadastro" element={<Register />} />
      </Route>
      <Route element={<Private />}>
        <Route path="/" element={later(<Dashboard />)} />
        <Route path="/gastos" element={<Expenses />} />
        <Route path="/entradas" element={<Incomes />} />
        <Route path="/cartoes" element={<Cards />} />
        <Route path="/parceiro" element={later(<Partner />)} />
        <Route path="/perfil" element={<Profile />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
