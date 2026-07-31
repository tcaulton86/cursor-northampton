import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import 'bootstrap/dist/css/bootstrap.min.css'
import './index.css'
import { AuthProvider } from './auth'
import { ThemeProvider } from './theme'
import AppNavbar from './components/AppNavbar'
import RequireAuth from './components/RequireAuth'
import HomePage from './pages/HomePage'
import AttendeeLoginPage from './pages/AttendeeLoginPage'
import AttendeePortalPage from './pages/AttendeePortalPage'
import AdminLoginPage from './pages/AdminLoginPage'
import AdminDashboardPage from './pages/AdminDashboardPage'

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <AppNavbar />
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<AttendeeLoginPage />} />
            <Route
              path="/portal"
              element={
                <RequireAuth role="attendee">
                  <AttendeePortalPage />
                </RequireAuth>
              }
            />
            <Route path="/admin/login" element={<AdminLoginPage />} />
            <Route
              path="/admin"
              element={
                <RequireAuth role="admin">
                  <AdminDashboardPage />
                </RequireAuth>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  )
}
