import { Button, Container } from 'react-bootstrap'
import { Link } from 'react-router-dom'

export default function HomePage() {
  return (
    <section className="cn-hero">
      <Container>
        <div className="cn-hero-inner">
          <div className="cn-brand cn-gradient-text display-5 mb-3">Cursor Northampton</div>
          <h1>Your Cursor AI credits, ready for the meetup.</h1>
          <p>
            A community for builders in Northampton exploring Cursor AI. Attendees receive a unique
            referral credit — sign in with the email you registered with to view your QR code and
            link.
          </p>
          <div className="d-flex flex-wrap gap-3 mt-4">
            <Button as={Link} to="/login" size="lg" className="cn-btn-gradient cn-cta-pulse px-4">
              Open attendee portal
            </Button>
            <Button as={Link} to="/admin/login" variant="outline-secondary" size="lg">
              Admin
            </Button>
          </div>
        </div>
      </Container>
    </section>
  )
}
