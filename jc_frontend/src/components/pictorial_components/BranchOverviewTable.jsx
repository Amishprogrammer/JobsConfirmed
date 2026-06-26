import { useEffect, useState } from "react";
import { Card, Table, Spinner, Dropdown, Badge, ProgressBar } from "react-bootstrap";
import { apiFetch } from "../../utils/APIFetcher";

const DURATION_OPTIONS = [7, 14, 30, 60, 90];

export default function BranchOverviewTable({
  BACKEND_API_URL,
  token,
  email,
  role,
  college_id,
}) {
  const [duration, setDuration] = useState(30);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      try {
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/metrics/${college_id}/branches/overview?duration=${duration}`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email, role }),
            },
          }
        );
        const json = await res.json();
        if (!cancelled) setData(json);
      } catch (err) {
        console.error("Failed to load branch overview:", err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [BACKEND_API_URL, token, email, role, college_id, duration]);

  return (
    <Card className="border-0 shadow-sm mb-4" style={{ borderRadius: 12 }}>
      <Card.Body>
        <div className="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
          <h5 className="mb-0 fw-bold">Branch Overview</h5>
          <Dropdown onSelect={(k) => setDuration(parseInt(k, 10))}>
            <Dropdown.Toggle size="sm" style={{ backgroundColor: "#282E3F", border: "none" }}>
              Last {duration} days
            </Dropdown.Toggle>
            <Dropdown.Menu>
              {DURATION_OPTIONS.map((d) => (
                <Dropdown.Item key={d} eventKey={d}>
                  Last {d} days
                </Dropdown.Item>
              ))}
            </Dropdown.Menu>
          </Dropdown>
        </div>

        {loading ? (
          <div className="text-center py-4">
            <Spinner animation="border" size="sm" />
          </div>
        ) : !data || !data.branches?.length ? (
          <p className="text-muted text-center py-4 mb-0">
            No branches configured yet. Add branches under Administration → Branches.
          </p>
        ) : (
          <div className="table-responsive">
            <Table hover className="align-middle mb-0">
              <thead className="table-light">
                <tr>
                  <th>Branch</th>
                  <th className="text-end">Students</th>
                  <th>Engagement</th>
                  <th className="text-end">Logins</th>
                  <th className="text-end">Job Clicks</th>
                  <th className="text-end">Profile Clicks</th>
                  <th>Placement</th>
                </tr>
              </thead>
              <tbody>
                {data.branches.map((row) => (
                  <tr key={row.branch_id || "unassigned"}>
                    <td>
                      <div className="fw-semibold">{row.label}</div>
                      <Badge bg="light" text="dark" className="border">
                        {row.code}
                      </Badge>
                    </td>
                    <td className="text-end">{row.student_count}</td>
                    <td style={{ minWidth: 160 }}>
                      <div className="d-flex align-items-center gap-2">
                        <ProgressBar
                          now={row.engagement_rate}
                          style={{ flex: 1, height: 8 }}
                          variant={
                            row.engagement_rate >= 60
                              ? "success"
                              : row.engagement_rate >= 30
                              ? "warning"
                              : "danger"
                          }
                        />
                        <small className="text-muted">{row.engagement_rate}%</small>
                      </div>
                    </td>
                    <td className="text-end">{row.logins.toLocaleString()}</td>
                    <td className="text-end">{row.job_clicks.toLocaleString()}</td>
                    <td className="text-end">{row.profile_clicks.toLocaleString()}</td>
                    <td>
                      <div className="d-flex flex-column gap-1">
                        <small>
                          <span className="text-success fw-semibold">{row.placed_count ?? 0} placed</span>
                          {" · "}
                          <span className="text-primary fw-semibold">
                            {row.offered_count ?? row.placement?.offered ?? 0} offered
                          </span>
                          {" · "}
                          <span className="text-muted">{row.placement_rate ?? 0}% rate</span>
                        </small>
                        <small className="text-muted">
                          {row.placement?.interviewing ?? 0} interviewing ·{" "}
                          {row.placement?.seeking ?? 0} seeking
                        </small>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
              {data.totals && (
                <tfoot className="table-light">
                  <tr>
                    <td className="fw-bold">All branches</td>
                    <td className="text-end fw-bold">{data.totals.student_count}</td>
                    <td>
                      <div className="d-flex align-items-center gap-2">
                        <ProgressBar
                          now={data.totals.engagement_rate}
                          style={{ flex: 1, height: 8 }}
                          variant="info"
                        />
                        <small className="text-muted">{data.totals.engagement_rate}%</small>
                      </div>
                    </td>
                    <td className="text-end fw-bold">{data.totals.logins.toLocaleString()}</td>
                    <td className="text-end fw-bold">{data.totals.job_clicks.toLocaleString()}</td>
                    <td className="text-end fw-bold">
                      {data.totals.profile_clicks.toLocaleString()}
                    </td>
                    <td className="fw-bold">
                      {data.totals.placed_count ?? 0} placed ·{" "}
                      {data.totals.offered_count ?? data.totals.placement?.offered ?? 0} offered ·{" "}
                      {data.totals.placement_rate ?? 0}%
                    </td>
                  </tr>
                </tfoot>
              )}
            </Table>
          </div>
        )}
      </Card.Body>
    </Card>
  );
}
