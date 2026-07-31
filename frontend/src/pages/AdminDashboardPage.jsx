import { useCallback, useEffect, useState } from 'react'
import {
  Alert,
  Badge,
  Button,
  Card,
  Col,
  Container,
  Form,
  Modal,
  Row,
  Spinner,
  Table,
} from 'react-bootstrap'
import api from '../api/client'

function StatCard({ label, value }) {
  return (
    <Card className="cn-card border-0 cn-stat h-100">
      <div className="label">{label}</div>
      <div className="value cn-gradient-text">{value}</div>
    </Card>
  )
}

function CsvUploadPanel({ title, previewEndpoint, importEndpoint, onDone }) {
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const runPreview = async () => {
    if (!file) return
    setBusy(true)
    setError('')
    setResult(null)
    try {
      const form = new FormData()
      form.append('file', file)
      const { data } = await api.post(previewEndpoint, form)
      setPreview(data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Preview failed')
    } finally {
      setBusy(false)
    }
  }

  const runImport = async () => {
    if (!file) return
    setBusy(true)
    setError('')
    try {
      const form = new FormData()
      form.append('file', file)
      const { data } = await api.post(importEndpoint, form)
      setResult(data)
      onDone?.()
    } catch (err) {
      setError(err.response?.data?.detail || 'Import failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Card className="cn-card border-0 mb-4">
      <Card.Body className="p-4">
        <h5 className="mb-3">{title}</h5>
        {error && <Alert variant="danger">{String(error)}</Alert>}
        {result && (
          <Alert variant="success">
            Imported {result.imported}, updated {result.updated}, skipped {result.skipped}
          </Alert>
        )}
        <Form.Group className="mb-3">
          <Form.Control
            type="file"
            accept=".csv,text/csv"
            onChange={(e) => {
              setFile(e.target.files?.[0] || null)
              setPreview(null)
              setResult(null)
            }}
          />
        </Form.Group>
        <div className="d-flex flex-wrap gap-2 mb-3">
          <Button variant="outline-secondary" disabled={!file || busy} onClick={runPreview}>
            Preview
          </Button>
          <Button className="cn-btn-gradient" disabled={!file || busy} onClick={runImport}>
            Import
          </Button>
        </div>
        {preview && (
          <div>
            <p className="small text-secondary">
              {preview.valid_rows} valid / {preview.invalid_rows} invalid of {preview.total_rows}{' '}
              rows
            </p>
            <div className="cn-preview cn-table-wrap">
              <Table size="sm" hover>
                <thead>
                  <tr>
                    <th>Row</th>
                    <th>Status</th>
                    <th>Data</th>
                    <th>Errors</th>
                  </tr>
                </thead>
                <tbody>
                  {preview.rows.slice(0, 50).map((row) => (
                    <tr key={row.row_number}>
                      <td>{row.row_number}</td>
                      <td>
                        <Badge bg={row.valid ? 'success' : 'danger'}>
                          {row.valid ? 'ok' : 'error'}
                        </Badge>
                      </td>
                      <td className="cn-mono small">{JSON.stringify(row.data)}</td>
                      <td className="small text-danger">{row.errors?.join('; ')}</td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </div>
          </div>
        )}
      </Card.Body>
    </Card>
  )
}

export default function AdminDashboardPage() {
  const [stats, setStats] = useState(null)
  const [attendees, setAttendees] = useState([])
  const [availableCodes, setAvailableCodes] = useState([])
  const [q, setQ] = useState('')
  const [mapped, setMapped] = useState('all')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [mapBusy, setMapBusy] = useState(false)
  const [editAttendee, setEditAttendee] = useState(null)
  const [reassignTarget, setReassignTarget] = useState(null)
  const [reassignCodeId, setReassignCodeId] = useState('')

  const refresh = useCallback(async () => {
    setError('')
    try {
      const [statsRes, attendeesRes, codesRes] = await Promise.all([
        api.get('/admin/stats'),
        api.get('/admin/attendees', { params: { q: q || undefined, mapped } }),
        api.get('/admin/referral-codes', { params: { status: 'available' } }),
      ])
      setStats(statsRes.data)
      setAttendees(attendeesRes.data)
      setAvailableCodes(codesRes.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load dashboard')
    } finally {
      setLoading(false)
    }
  }, [q, mapped])

  useEffect(() => {
    refresh()
  }, [refresh])

  const mapCredits = async () => {
    setMapBusy(true)
    setMessage('')
    setError('')
    try {
      const { data } = await api.post('/admin/map-credits')
      setMessage(data.message)
      await refresh()
    } catch (err) {
      setError(err.response?.data?.detail || 'Mapping failed')
    } finally {
      setMapBusy(false)
    }
  }

  const exportCsv = async () => {
    const res = await api.get('/admin/export', { responseType: 'blob' })
    const url = URL.createObjectURL(res.data)
    const a = document.createElement('a')
    a.href = url
    a.download = 'credit_mappings.csv'
    a.click()
    URL.revokeObjectURL(url)
  }

  const deleteAttendee = async (id) => {
    if (!window.confirm('Delete this attendee? Their referral code will be released.')) return
    await api.delete(`/admin/attendees/${id}`)
    await refresh()
  }

  const saveAttendee = async () => {
    if (!editAttendee) return
    const { id, ...body } = editAttendee
    await api.patch(`/admin/attendees/${id}`, {
      name: body.name,
      email: body.email,
      phone: body.phone,
      first_name: body.first_name,
      last_name: body.last_name,
    })
    setEditAttendee(null)
    await refresh()
  }

  const submitReassign = async () => {
    if (!reassignTarget || !reassignCodeId) return
    await api.post('/admin/reassign', {
      attendee_id: reassignTarget.id,
      referral_code_id: Number(reassignCodeId),
    })
    setReassignTarget(null)
    setReassignCodeId('')
    await refresh()
  }

  if (loading) {
    return (
      <Container className="cn-page text-center py-5">
        <Spinner animation="border" />
      </Container>
    )
  }

  return (
    <Container className="cn-page">
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-4">
        <div>
          <h2 className="cn-brand mb-1">Admin dashboard</h2>
          <p className="text-secondary mb-0">Import CSVs, map credits, and manage assignments.</p>
        </div>
        <div className="d-flex flex-wrap gap-2">
          <Button className="cn-btn-gradient" disabled={mapBusy} onClick={mapCredits}>
            {mapBusy ? 'Mapping…' : 'Map Credits'}
          </Button>
          <Button variant="outline-secondary" onClick={exportCsv}>
            Export CSV
          </Button>
        </div>
      </div>

      {message && <Alert variant="success">{message}</Alert>}
      {error && <Alert variant="danger">{String(error)}</Alert>}

      {stats && (
        <Row className="g-3 mb-4">
          <Col xs={6} md={4} lg>
            <StatCard label="Attendees" value={stats.total_attendees} />
          </Col>
          <Col xs={6} md={4} lg>
            <StatCard label="Referral credits" value={stats.total_referral_credits} />
          </Col>
          <Col xs={6} md={4} lg>
            <StatCard label="Assigned" value={stats.assigned_credits} />
          </Col>
          <Col xs={6} md={4} lg>
            <StatCard label="Remaining" value={stats.remaining_credits} />
          </Col>
          <Col xs={6} md={4} lg>
            <StatCard label="Redeemed" value={stats.redeemed_credits} />
          </Col>
          <Col xs={6} md={4} lg>
            <StatCard label="Unmapped" value={stats.unmapped_attendees} />
          </Col>
        </Row>
      )}

      <Row>
        <Col lg={6}>
          <CsvUploadPanel
            title="Upload attendees CSV"
            previewEndpoint="/admin/attendees/preview"
            importEndpoint="/admin/attendees/import"
            onDone={refresh}
          />
        </Col>
        <Col lg={6}>
          <CsvUploadPanel
            title="Upload referral codes CSV"
            previewEndpoint="/admin/referral-codes/preview"
            importEndpoint="/admin/referral-codes/import"
            onDone={refresh}
          />
        </Col>
      </Row>

      <Card className="cn-card border-0">
        <Card.Body className="p-4">
          <div className="d-flex flex-wrap gap-3 align-items-end mb-3">
            <Form.Group className="flex-grow-1" style={{ minWidth: 200 }}>
              <Form.Label>Search</Form.Label>
              <Form.Control
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Name or email"
              />
            </Form.Group>
            <Form.Group>
              <Form.Label>Filter</Form.Label>
              <Form.Select value={mapped} onChange={(e) => setMapped(e.target.value)}>
                <option value="all">All</option>
                <option value="mapped">Mapped</option>
                <option value="unmapped">Unmapped</option>
              </Form.Select>
            </Form.Group>
            <Button variant="outline-secondary" onClick={refresh}>
              Refresh
            </Button>
          </div>

          <div className="cn-table-wrap">
            <Table hover responsive>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Code</th>
                  <th>Status</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {attendees.map((a) => (
                  <tr key={a.id}>
                    <td>{a.name}</td>
                    <td>{a.email}</td>
                    <td className="cn-mono">{a.referral_code?.code || '—'}</td>
                    <td>
                      {a.referral_code ? (
                        <Badge bg="success">{a.referral_code.status}</Badge>
                      ) : (
                        <Badge bg="secondary">unmapped</Badge>
                      )}
                    </td>
                    <td className="text-nowrap">
                      <Button
                        size="sm"
                        variant="outline-secondary"
                        className="me-1"
                        onClick={() => setEditAttendee({ ...a })}
                      >
                        Edit
                      </Button>
                      <Button
                        size="sm"
                        variant="outline-secondary"
                        className="me-1"
                        onClick={() => {
                          setReassignTarget(a)
                          setReassignCodeId('')
                        }}
                      >
                        Reassign
                      </Button>
                      <Button size="sm" variant="outline-danger" onClick={() => deleteAttendee(a.id)}>
                        Delete
                      </Button>
                    </td>
                  </tr>
                ))}
                {attendees.length === 0 && (
                  <tr>
                    <td colSpan={5} className="text-secondary text-center py-4">
                      No attendees yet — import a CSV to get started.
                    </td>
                  </tr>
                )}
              </tbody>
            </Table>
          </div>

          {availableCodes.length > 0 && (
            <div className="mt-4">
              <h6 className="text-secondary">Unused referral codes ({availableCodes.length})</h6>
              <div className="cn-mono small">
                {availableCodes.map((c) => c.code).join(', ')}
              </div>
            </div>
          )}
        </Card.Body>
      </Card>

      <Modal show={Boolean(editAttendee)} onHide={() => setEditAttendee(null)} centered>
        <Modal.Header closeButton>
          <Modal.Title>Edit attendee</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {editAttendee && (
            <>
              <Form.Group className="mb-3">
                <Form.Label>Name</Form.Label>
                <Form.Control
                  value={editAttendee.name || ''}
                  onChange={(e) => setEditAttendee({ ...editAttendee, name: e.target.value })}
                />
              </Form.Group>
              <Form.Group className="mb-3">
                <Form.Label>Email</Form.Label>
                <Form.Control
                  type="email"
                  value={editAttendee.email || ''}
                  onChange={(e) => setEditAttendee({ ...editAttendee, email: e.target.value })}
                />
              </Form.Group>
              <Form.Group className="mb-3">
                <Form.Label>Phone</Form.Label>
                <Form.Control
                  value={editAttendee.phone || ''}
                  onChange={(e) => setEditAttendee({ ...editAttendee, phone: e.target.value })}
                />
              </Form.Group>
            </>
          )}
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={() => setEditAttendee(null)}>
            Cancel
          </Button>
          <Button className="cn-btn-gradient" onClick={saveAttendee}>
            Save
          </Button>
        </Modal.Footer>
      </Modal>

      <Modal show={Boolean(reassignTarget)} onHide={() => setReassignTarget(null)} centered>
        <Modal.Header closeButton>
          <Modal.Title>Reassign code</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {reassignTarget && (
            <>
              <p>
                Assign a new available code to <strong>{reassignTarget.name}</strong>. The previous
                code (if any) returns to the pool.
              </p>
              <Form.Select
                value={reassignCodeId}
                onChange={(e) => setReassignCodeId(e.target.value)}
              >
                <option value="">Select available code…</option>
                {availableCodes.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.code}
                  </option>
                ))}
              </Form.Select>
              {availableCodes.length === 0 && (
                <Alert variant="warning" className="mt-3 mb-0">
                  No available codes left. Import more referral codes.
                </Alert>
              )}
            </>
          )}
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={() => setReassignTarget(null)}>
            Cancel
          </Button>
          <Button
            className="cn-btn-gradient"
            disabled={!reassignCodeId}
            onClick={submitReassign}
          >
            Reassign
          </Button>
        </Modal.Footer>
      </Modal>
    </Container>
  )
}
