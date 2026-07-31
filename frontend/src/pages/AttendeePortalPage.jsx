import { useEffect, useRef, useState } from 'react'
import { Alert, Button, Card, Col, Container, Row, Spinner } from 'react-bootstrap'
import { QRCodeCanvas } from 'qrcode.react'
import api from '../api/client'
import { useAuth } from '../auth'

export default function AttendeePortalPage() {
  const { name } = useAuth()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)
  const [loading, setLoading] = useState(true)
  const qrRef = useRef(null)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const { data: me } = await api.get('/attendee/me')
        if (!cancelled) setData(me)
      } catch (err) {
        if (!cancelled) setError(err.response?.data?.detail || 'Failed to load your referral')
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  const copyLink = async () => {
    if (!data?.url) return
    await navigator.clipboard.writeText(data.url)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const downloadQr = () => {
    const canvas = qrRef.current?.querySelector('canvas')
    if (!canvas) return
    const link = document.createElement('a')
    link.download = `cursor-referral-${data.code || 'qr'}.png`
    link.href = canvas.toDataURL('image/png')
    link.click()
  }

  if (loading) {
    return (
      <Container className="cn-page text-center py-5">
        <Spinner animation="border" role="status" />
      </Container>
    )
  }

  return (
    <Container className="cn-page">
      <Row className="justify-content-center">
        <Col lg={8}>
          <Card className="cn-card border-0">
            <Card.Body className="p-4 p-md-5 text-center">
              <h2 className="cn-brand mb-1">Welcome{name ? `, ${name.split(' ')[0]}` : ''}</h2>
              <p className="text-secondary mb-4">Your Cursor AI referral credit</p>
              {error && <Alert variant="danger">{error}</Alert>}
              {!error && data && !data.assigned && (
                <Alert variant="warning">
                  No referral code assigned yet. Check back after the organizers finish mapping
                  credits.
                </Alert>
              )}
              {data?.assigned && (
                <>
                  <div className="cn-qr-wrap mx-auto mb-4" ref={qrRef}>
                    <QRCodeCanvas value={data.url} size={220} level="M" includeMargin />
                  </div>
                  <div className="mb-2 text-secondary small">Referral code</div>
                  <div className="cn-mono fs-4 mb-3 cn-gradient-text">{data.code}</div>
                  <div className="mb-2 text-secondary small">Referral URL</div>
                  <div className="cn-mono small text-break mb-4 px-md-4">{data.url}</div>
                  <div className="d-flex flex-wrap justify-content-center gap-2">
                    <Button className="cn-btn-gradient" onClick={copyLink}>
                      {copied ? 'Copied!' : 'Copy referral link'}
                    </Button>
                    <Button variant="outline-secondary" onClick={downloadQr}>
                      Download QR
                    </Button>
                  </div>
                </>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  )
}
