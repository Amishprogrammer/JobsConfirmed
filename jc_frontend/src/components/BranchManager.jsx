import { useEffect, useState } from "react";
import {
  Button,
  Card,
  Spinner,
  Modal,
  Form,
  Alert,
  Row,
  Col,
  Badge,
} from "react-bootstrap";
import {
  FaArrowLeft,
  FaPlus,
  FaPencilAlt,
  FaTrash,
  FaCodeBranch,
} from "react-icons/fa";
import { apiFetch } from "../utils/APIFetcher";

export default function BranchManager({
  onBack,
  BACKEND_API_URL,
  token,
  email,
  role,
  college_id,
  user_permissions,
}) {
  const [branches, setBranches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshTick, setRefreshTick] = useState(0);

  const [showModal, setShowModal] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState({ name: "", code: "", description: "" });
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState("");

  const [showDelete, setShowDelete] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const canManage = user_permissions?.includes("manage_branches");

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      try {
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/branches/${college_id}`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email, role }),
            },
          }
        );
        const json = await res.json();
        if (!cancelled) setBranches(json.branches || []);
      } catch (err) {
        console.error("Error loading branches:", err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [BACKEND_API_URL, token, email, role, college_id, refreshTick]);

  const openCreate = () => {
    setEditingId(null);
    setForm({ name: "", code: "", description: "" });
    setModalError("");
    setShowModal(true);
  };

  const openEdit = (branch) => {
    setEditingId(branch._id);
    setForm({
      name: branch.name,
      code: branch.code,
      description: branch.description || "",
    });
    setModalError("");
    setShowModal(true);
  };

  const submitForm = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setModalError("");
    try {
      const url = editingId
        ? `${BACKEND_API_URL}/api/branches/${editingId}`
        : `${BACKEND_API_URL}/api/branches/${college_id}`;
      const method = editingId ? "PATCH" : "POST";
      const res = await apiFetch(url, {
        method,
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
          Key: JSON.stringify({ email, role }),
        },
        body: JSON.stringify(form),
      });
      const data = await res.json();
      if (!res.ok) {
        setModalError(data.message || "Failed to save branch");
      } else {
        setShowModal(false);
        setRefreshTick((t) => t + 1);
      }
    } catch {
      setModalError("Network error.");
    } finally {
      setSubmitting(false);
    }
  };

  const confirmDelete = async () => {
    setDeleting(true);
    try {
      const res = await apiFetch(
        `${BACKEND_API_URL}/api/branches/${deleteTarget._id}`,
        {
          method: "DELETE",
          headers: {
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email, role }),
          },
        }
      );
      if (res.ok) {
        setShowDelete(false);
        setDeleteTarget(null);
        setRefreshTick((t) => t + 1);
      }
    } catch (err) {
      console.error("Delete failed:", err);
    } finally {
      setDeleting(false);
    }
  };

  if (loading) {
    return (
      <div className="text-center mt-5">
        <Spinner animation="border" />
      </div>
    );
  }

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-3">
        <Button onClick={onBack} style={{ backgroundColor: "#282E3F", border: "none" }}>
          <FaArrowLeft className="me-2" /> Back
        </Button>
        {canManage && (
          <Button onClick={openCreate} style={{ backgroundColor: "#282E3F", border: "none" }}>
            <FaPlus className="me-2" /> Add Branch
          </Button>
        )}
      </div>

      <div
        className="w-100 border rounded shadow-sm p-2 text-white mb-4"
        style={{ backgroundColor: "#282E3F" }}
      >
        <h4 className="mb-0 text-center">Branches</h4>
      </div>

      {branches.length === 0 ? (
        <Card className="border-0 shadow-sm" style={{ borderRadius: 12 }}>
          <Card.Body className="text-center py-5">
            <FaCodeBranch size={48} className="text-muted mb-3" />
            <h5>No branches yet</h5>
            <p className="text-muted mb-3">
              Create branches (e.g., CSE, IT, EE) so you can scope analytics and team access by department.
            </p>
            {canManage && (
              <Button onClick={openCreate} style={{ backgroundColor: "#282E3F", border: "none" }}>
                <FaPlus className="me-2" /> Add your first branch
              </Button>
            )}
          </Card.Body>
        </Card>
      ) : (
        <Row className="g-3">
          {branches.map((branch) => (
            <Col key={branch._id} md={6} lg={4}>
              <Card className="border-0 shadow-sm h-100" style={{ borderRadius: 12 }}>
                <Card.Body className="d-flex flex-column">
                  <div className="d-flex align-items-start justify-content-between">
                    <div>
                      <h5 className="mb-1">{branch.name}</h5>
                      <Badge bg="dark" className="me-2">
                        {branch.code}
                      </Badge>
                      <Badge bg={branch.isActive ? "success" : "secondary"}>
                        {branch.isActive ? "Active" : "Inactive"}
                      </Badge>
                    </div>
                    <FaCodeBranch className="text-muted" />
                  </div>
                  {branch.description && (
                    <p className="text-muted small mt-2 mb-0">{branch.description}</p>
                  )}
                  <div className="mt-auto pt-3 d-flex justify-content-between align-items-center">
                    <small className="text-muted">
                      {branch.student_count} student
                      {branch.student_count === 1 ? "" : "s"}
                    </small>
                    {canManage && (
                      <div className="d-flex gap-1">
                        <Button
                          variant="outline-secondary"
                          size="sm"
                          onClick={() => openEdit(branch)}
                        >
                          <FaPencilAlt />
                        </Button>
                        <Button
                          variant="outline-danger"
                          size="sm"
                          onClick={() => {
                            setDeleteTarget(branch);
                            setShowDelete(true);
                          }}
                        >
                          <FaTrash />
                        </Button>
                      </div>
                    )}
                  </div>
                </Card.Body>
              </Card>
            </Col>
          ))}
        </Row>
      )}

      <Modal show={showModal} onHide={() => setShowModal(false)} centered backdrop="static">
        <Form onSubmit={submitForm}>
          <Modal.Header closeButton>
            <Modal.Title>{editingId ? "Edit branch" : "New branch"}</Modal.Title>
          </Modal.Header>
          <Modal.Body>
            {modalError && <Alert variant="danger">{modalError}</Alert>}
            <Form.Group className="mb-3">
              <Form.Label>Name</Form.Label>
              <Form.Control
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="e.g. Computer Science Engineering"
                required
                minLength={2}
                maxLength={120}
              />
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label>Code</Form.Label>
              <Form.Control
                value={form.code}
                onChange={(e) =>
                  setForm({ ...form, code: e.target.value.toUpperCase().slice(0, 16) })
                }
                placeholder="e.g. CSE"
                required
                minLength={2}
                maxLength={16}
                style={{ textTransform: "uppercase" }}
              />
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label>Description (optional)</Form.Label>
              <Form.Control
                as="textarea"
                rows={2}
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                maxLength={500}
              />
            </Form.Group>
          </Modal.Body>
          <Modal.Footer>
            <Button variant="secondary" onClick={() => setShowModal(false)}>
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={submitting}
              style={{ backgroundColor: "#282E3F", border: "none" }}
            >
              {submitting ? "Saving…" : editingId ? "Save changes" : "Add branch"}
            </Button>
          </Modal.Footer>
        </Form>
      </Modal>

      <Modal show={showDelete} onHide={() => setShowDelete(false)} centered backdrop="static">
        <Modal.Header closeButton>
          <Modal.Title>Delete branch</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <p>
            Delete <strong>{deleteTarget?.name}</strong>? Students currently in this branch
            will be marked Unassigned. This cannot be undone.
          </p>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setShowDelete(false)}>
            Cancel
          </Button>
          <Button variant="danger" onClick={confirmDelete} disabled={deleting}>
            {deleting ? "Deleting…" : "Delete branch"}
          </Button>
        </Modal.Footer>
      </Modal>
    </div>
  );
}
