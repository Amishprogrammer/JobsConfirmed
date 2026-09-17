import { useEffect, useState, useRef, useCallback, lazy } from "react";
import { Button, Badge, Collapse, Spinner, Form } from "react-bootstrap";
import { FaCheck, FaExternalLinkAlt } from "react-icons/fa";
import { apiFetch } from "../utils/APIFetcher";

const NoPermission = lazy(() => import("./NoPermission"));

const CONFIDENCE_COLOR = { high: "success", low: "warning", skipped: "secondary" };

export default function ApplicationReviewQueue({
  token,
  BACKEND_API_URL,
  email,
  role,
  user_permissions,
  no_permission_callback,
}) {
  const [drafts, setDrafts] = useState([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(false);
  const [expandedId, setExpandedId] = useState(null);
  const [selectedIds, setSelectedIds] = useState(new Set());
  const [editedAnswers, setEditedAnswers] = useState({});
  const [approving, setApproving] = useState(false);

  const observer = useRef();
  const authHeaders = {
    Authorization: `Bearer ${token}`,
    Key: JSON.stringify({ email, role }),
  };

  const lastDraftRef = useCallback(
    (node) => {
      if (loading) return;
      if (observer.current) observer.current.disconnect();
      observer.current = new IntersectionObserver((entries) => {
        if (entries[0].isIntersecting && hasMore) {
          setPage((prev) => prev + 1);
        }
      });
      if (node) observer.current.observe(node);
    },
    [loading, hasMore]
  );

  useEffect(() => {
    setDrafts([]);
    setPage(1);
    setHasMore(true);
  }, [email, role]);

  useEffect(() => {
    if (!user_permissions.includes("manage_own_applications")) return;

    const fetchDrafts = async () => {
      setLoading(true);
      try {
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/application-drafts?page=${page}&limit=10`,
          { headers: authHeaders }
        );
        if (res.ok) {
          const data = await res.json();
          setDrafts((prev) => (page === 1 ? data.drafts : [...prev, ...data.drafts]));
          setHasMore(page < data.totalPages);
        } else {
          console.error("Failed to fetch application drafts");
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    fetchDrafts();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, token, BACKEND_API_URL, email, role]);

  const toggleSelect = (id) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const handleAnswerChange = (draftId, answerIndex, value) => {
    setEditedAnswers((prev) => ({
      ...prev,
      [draftId]: { ...(prev[draftId] || {}), [answerIndex]: value },
    }));
  };

  const saveAnswerEdits = async (draft) => {
    const edits = editedAnswers[draft._id];
    if (!edits) return;

    const answers = draft.answers.map((a, i) => ({
      edited_answer: edits[i] !== undefined ? edits[i] : a.edited_answer,
    }));

    try {
      const res = await apiFetch(`${BACKEND_API_URL}/api/application-drafts/${draft._id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json", ...authHeaders },
        body: JSON.stringify({ answers }),
      });
      if (res.ok) {
        const data = await res.json();
        setDrafts((prev) => prev.map((d) => (d._id === draft._id ? data.draft : d)));
      } else {
        console.error("Failed to save answer edits");
      }
    } catch (err) {
      console.error(err);
    }
  };

  const bulkApprove = async () => {
    if (selectedIds.size === 0) return;
    setApproving(true);
    try {
      const res = await apiFetch(`${BACKEND_API_URL}/api/application-drafts/bulk-approve`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders },
        body: JSON.stringify({ ids: Array.from(selectedIds) }),
      });
      if (res.ok) {
        setDrafts((prev) => prev.filter((d) => !selectedIds.has(d._id)));
        setSelectedIds(new Set());
      } else {
        console.error("Failed to bulk-approve drafts");
      }
    } catch (err) {
      console.error(err);
    } finally {
      setApproving(false);
    }
  };

  if (!user_permissions.includes("manage_own_applications")) {
    return <NoPermission action={no_permission_callback} params={""} />;
  }

  return (
    <div style={{ paddingBottom: selectedIds.size > 0 ? "70px" : 0 }}>
      <div
        className="w-100 border rounded shadow-sm p-2 text-white mb-3"
        style={{ backgroundColor: "#282E3F" }}
      >
        <h4 className="mb-0" style={{ textAlign: "center" }}>
          Application Review Queue
        </h4>
      </div>

      {drafts.map((draft, index) => {
        const isLast = index === drafts.length - 1;
        const job = draft.job || {};
        return (
          <div
            key={draft._id}
            ref={isLast ? lastDraftRef : null}
            className="border rounded mb-3 p-3"
            style={{ backgroundColor: "#EBECF2" }}
          >
            <div className="d-flex align-items-start gap-2">
              <Form.Check
                type="checkbox"
                checked={selectedIds.has(draft._id)}
                onChange={() => toggleSelect(draft._id)}
                className="mt-1"
              />
              <div
                className="flex-grow-1 d-flex justify-content-between align-items-center"
                style={{ cursor: "pointer" }}
                onClick={() => setExpandedId(expandedId === draft._id ? null : draft._id)}
              >
                <div>
                  <h5 className="mb-0">{job.job_title || "Untitled role"}</h5>
                  <small className="text-muted">
                    {job.company || "Unknown company"} · {draft.answers.length} question
                    {draft.answers.length === 1 ? "" : "s"} drafted
                  </small>
                </div>
                <Badge bg={draft.status === "edited" ? "info" : "secondary"}>{draft.status}</Badge>
              </div>
            </div>

            <Collapse in={expandedId === draft._id}>
              <div className="mt-3">
                {job.job_link && (
                  <p>
                    <a href={job.job_link} target="_blank" rel="noopener noreferrer">
                      View on LinkedIn <FaExternalLinkAlt size={12} />
                    </a>
                  </p>
                )}

                {draft.answers.map((a, i) => (
                  <div key={i} className="mb-3">
                    <div className="d-flex align-items-center gap-2 mb-1">
                      <strong>{a.question_text}</strong>
                      <Badge bg={CONFIDENCE_COLOR[a.confidence] || "secondary"}>
                        {a.confidence === "skipped" ? "left for you to fill in" : `${a.confidence} confidence`}
                      </Badge>
                    </div>
                    {a.options?.length > 0 ? (
                      <Form.Select
                        value={editedAnswers[draft._id]?.[i] ?? a.edited_answer ?? a.drafted_answer}
                        onChange={(e) => handleAnswerChange(draft._id, i, e.target.value)}
                      >
                        {a.options.map((opt) => (
                          <option key={opt} value={opt}>
                            {opt}
                          </option>
                        ))}
                      </Form.Select>
                    ) : (
                      <Form.Control
                        as={a.field_type === "textarea" ? "textarea" : "input"}
                        rows={a.field_type === "textarea" ? 3 : undefined}
                        value={
                          editedAnswers[draft._id]?.[i] ?? a.edited_answer ?? a.drafted_answer
                        }
                        onChange={(e) => handleAnswerChange(draft._id, i, e.target.value)}
                      />
                    )}
                  </div>
                ))}

                <div className="d-flex justify-content-end gap-2 mt-3">
                  <Button variant="outline-secondary" onClick={() => saveAnswerEdits(draft)}>
                    Save edits
                  </Button>
                </div>
              </div>
            </Collapse>
          </div>
        );
      })}

      {loading && (
        <div className="text-center">
          <Spinner animation="border" />
        </div>
      )}
      {!hasMore && !loading && drafts.length === 0 && (
        <p className="text-center text-muted">
          No applications waiting for review right now.
        </p>
      )}
      {!hasMore && !loading && drafts.length > 0 && (
        <p className="text-center">No more drafts to review</p>
      )}

      {selectedIds.size > 0 && (
        <div
          className="d-flex justify-content-between align-items-center p-3 shadow"
          style={{
            position: "fixed",
            bottom: 0,
            left: 0,
            right: 0,
            backgroundColor: "#282E3F",
            zIndex: 1000,
          }}
        >
          <span className="text-white">{selectedIds.size} selected</span>
          <Button variant="success" disabled={approving} onClick={bulkApprove}>
            <FaCheck className="me-1" /> Approve {selectedIds.size}
          </Button>
        </div>
      )}
    </div>
  );
}
