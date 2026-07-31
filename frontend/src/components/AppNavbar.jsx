import { Container, Nav, Navbar, Button } from 'react-bootstrap'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'
import { useTheme } from '../theme'

export default function AppNavbar() {
  const { isAuthenticated, isAdmin, isAttendee, logout, name, email } = useAuth()
  const { theme, toggleTheme } = useTheme()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/')
  }

  return (
    <Navbar expand="lg" sticky="top" className="cn-navbar py-3">
      <Container>
        <Navbar.Brand as={Link} to="/" className="cn-brand cn-gradient-text fs-4 mb-0">
          Cursor Northampton
        </Navbar.Brand>
        <Navbar.Toggle aria-controls="cn-nav" />
        <Navbar.Collapse id="cn-nav">
          <Nav className="ms-auto align-items-lg-center gap-lg-2">
            <Nav.Link as={NavLink} to="/" end>
              Home
            </Nav.Link>
            {!isAuthenticated && (
              <>
                <Nav.Link as={NavLink} to="/login">
                  Attendee
                </Nav.Link>
                <Nav.Link as={NavLink} to="/admin/login">
                  Admin
                </Nav.Link>
              </>
            )}
            {isAttendee && (
              <Nav.Link as={NavLink} to="/portal">
                My Credits
              </Nav.Link>
            )}
            {isAdmin && (
              <Nav.Link as={NavLink} to="/admin">
                Dashboard
              </Nav.Link>
            )}
            <Button
              variant="outline-secondary"
              size="sm"
              className="ms-lg-2"
              onClick={toggleTheme}
              aria-label="Toggle color theme"
            >
              {theme === 'dark' ? 'Light' : 'Dark'}
            </Button>
            {isAuthenticated && (
              <>
                <span className="text-secondary small d-none d-lg-inline ms-lg-2">
                  {name || email}
                </span>
                <Button variant="outline-secondary" size="sm" onClick={handleLogout}>
                  Logout
                </Button>
              </>
            )}
          </Nav>
        </Navbar.Collapse>
      </Container>
    </Navbar>
  )
}
