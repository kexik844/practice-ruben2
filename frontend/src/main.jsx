import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, NavLink, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { AuthProvider, useAuth } from './auth'
import { LoginPage } from './pages/LoginPage'
import { TicketsPage } from './pages/TicketsPage'
import { CreatePage } from './pages/CreatePage'
import { TicketPage } from './pages/TicketPage'
import { ErrorMessage, Loading } from './ui'
import './styles.css'

function Home() {
  const { user } = useAuth()
  return <Navigate to={user?.role === 'Заявитель' ? '/tickets' : '/queue'} replace />
}

function Protected() {
  const { user, loading, startupError, restore } = useAuth()
  const location = useLocation()
  if (loading) return <main className="center"><Loading /></main>
  if (startupError) return <main className="center"><ErrorMessage message={startupError} retry={restore} /></main>
  if (!user) return <Navigate to="/login" state={{ from: location.pathname }} replace />
  return <Outlet />
}

function RoleGate({ allowed }) {
  const { user } = useAuth()
  return allowed.includes(user.role) ? <Outlet /> : <Home />
}

function Layout() {
  const { user, logout } = useAuth()
  const applicant = user.role === 'Заявитель'
  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><span className="brand-mark">S</span><div>Support Desk<small>Центр поддержки</small></div></div>
      <div className="nav-label">РАБОЧЕЕ ПРОСТРАНСТВО</div>
      <nav>
        {applicant ? <>
          <NavLink to="/tickets" end><span>▤</span> Мои обращения</NavLink>
          <NavLink to="/tickets/new"><span>＋</span> Создать обращение</NavLink>
        </> : <NavLink to="/queue"><span>▤</span> Очередь обработки</NavLink>}
      </nav>
      <div className="account">
        <div className="avatar">{user.username.slice(0, 1).toUpperCase()}</div>
        <div className="account-text"><strong>{user.username}</strong><small>{user.role}</small></div>
        <button className="logout" onClick={logout} aria-label="Выйти">↪</button>
      </div>
    </aside>
    <main className="workspace"><Outlet /></main>
  </div>
}

createRoot(document.getElementById('root')).render(
  <BrowserRouter>
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route element={<Protected />}>
          <Route element={<Layout />}>
            <Route index element={<Home />} />
            <Route element={<RoleGate allowed={['Заявитель']} />}>
              <Route path="/tickets" element={<TicketsPage key="mine" />} />
              <Route path="/tickets/new" element={<CreatePage />} />
            </Route>
            <Route element={<RoleGate allowed={['Исполнитель', 'Администратор']} />}>
              <Route path="/queue" element={<TicketsPage key="queue" queue />} />
            </Route>
            <Route path="/tickets/:id" element={<TicketPage />} />
            <Route path="*" element={<Home />} />
          </Route>
        </Route>
      </Routes>
    </AuthProvider>
  </BrowserRouter>
)
