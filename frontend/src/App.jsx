import { Routes, Route, Navigate } from 'react-router-dom'
import useAppStore from './store/useAppStore'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import NewClaimPage from './pages/NewClaimPage'
import EightDPage from './pages/EightDPage'
import UsersPage from './pages/UsersPage'
import Layout from './components/Layout'

function RequireAuth({ children }) {
  const token = useAppStore((s) => s.token)
  if (!token) return <Navigate to="/login" replace />
  return children
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="claims/new" element={<NewClaimPage />} />
        <Route path="claims/:id/edit" element={<NewClaimPage />} />
        <Route path="claims/:id/8d" element={<EightDPage />} />
        <Route path="users" element={<UsersPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}
