import { useState } from 'react'
import { Alert, Button, Card, Col, Container, Form, Row } from 'react-bootstrap'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'

export default function AttendeeLoginPage() {
  const { loginAttendee } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const onSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await loginAttendee(email.trim())
      navigate('/portal')
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed. Use the email you registered with.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <Container className="cn-page">
      <Row className="justify-content-center">
        <Col md={6} lg={5}>
          <Card className="cn-card border-0">
            <Card.Body className="p-4 p-md-5">
              <h2 className="cn-brand mb-2">Attendee login</h2>
              <p className="text-secondary mb-4">
                Passwordless — enter the email you used to register for Cursor Northampton.
              </p>
              {error && <Alert variant="danger">{error}</Alert>}
              <Form onSubmit={onSubmit}>
                <Form.Group className="mb-3" controlId="attendeeEmail">
                  <Form.Label>Email</Form.Label>
                  <Form.Control
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    autoComplete="email"
                  />
                </Form.Group>
                <Button type="submit" className="cn-btn-gradient w-100" disabled={loading}>
                  {loading ? 'Signing in…' : 'View my credits'}
                </Button>
              </Form>
              <p className="small text-secondary mt-3 mb-0">
                Admin? <Link to="/admin/login">Sign in here</Link>
              </p>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  )
}
