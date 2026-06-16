import { useEffect, useState } from "react";
import { Card, Spinner, Form } from "react-bootstrap";
import { apiFetch } from "../../utils/APIFetcher";

const STAGE_COLORS = [
  "#458ED9",
  "#3a7cc4",
  "#326faf",
  "#2a629a",
  "#cf982c",
  "#198754",
  "#10643f",
];

export default function PlacementFunnelChart({
  BACKEND_API_URL,
  token,
  email,
  role,
  college_id,
}) {
  const [branches, setBranches] = useState([]);
  const [selectedBranch, setSelectedBranch] = useState("");
  const [funnel, setFunnel] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    (async () => {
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
        console.error("Failed to load branches:", err);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [BACKEND_API_URL, token, email, role, college_id]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      try {
        const qs = selectedBranch ? `?branchId=${selectedBranch}` : "";
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/metrics/${college_id}/placement-funnel${qs}`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email, role }),
            },
          }
        );
        const json = await res.json();
        if (!cancelled) setFunnel(json);
      } catch (err) {
        console.error("Failed to load funnel:", err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [BACKEND_API_URL, token, email, role, college_id, selectedBranch]);

  const maxCount = funnel?.stages?.[0]?.count || 1;

  return (
    <Card className="border-0 shadow-sm mb-4" style={{ borderRadius: 12 }}>
      <Card.Body>
        <div className="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
          <h5 className="mb-0 fw-bold">Placement Funnel</h5>
          <Form.Select
            size="sm"
            value={selectedBranch}
            onChange={(e) => setSelectedBranch(e.target.value)}
            style={{ width: 240 }}
          >
            <option value="">All branches</option>
            {branches.map((b) => (
              <option key={b._id} value={b._id}>
                {b.name} ({b.code})
              </option>
            ))}
          </Form.Select>
        </div>

        {loading ? (
          <div className="text-center py-4">
            <Spinner animation="border" size="sm" />
          </div>
        ) : !funnel || !funnel.stages?.length ? (
          <p className="text-muted text-center py-4 mb-0">No data yet.</p>
        ) : (
          <div>
            {funnel.stages.map((stage, idx) => {
              const width = Math.max(8, (stage.count / maxCount) * 100);
              return (
                <div key={stage.key} className="mb-2">
                  <div className="d-flex justify-content-between small mb-1">
                    <span className="fw-semibold">{stage.label}</span>
                    <span className="text-muted">
                      {stage.count.toLocaleString()} · {stage.conversion_pct}%
                    </span>
                  </div>
                  <div
                    style={{
                      height: 28,
                      width: `${width}%`,
                      backgroundColor: STAGE_COLORS[idx % STAGE_COLORS.length],
                      borderRadius: 6,
                      transition: "width 0.4s ease",
                    }}
                  />
                </div>
              );
            })}
            <div className="text-muted small mt-3">
              Pool: {funnel.total.toLocaleString()} students
            </div>
          </div>
        )}
      </Card.Body>
    </Card>
  );
}
