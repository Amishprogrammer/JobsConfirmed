import { useEffect, useState } from "react";
import { Card, Form, Spinner, Dropdown } from "react-bootstrap";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { apiFetch } from "../../utils/APIFetcher";

const COLORS = [
  "#458ED9",
  "#198754",
  "#fd7e14",
  "#6f42c1",
  "#20c997",
  "#dc3545",
  "#0dcaf0",
  "#ffc107",
];

const METRIC_OPTIONS = [
  { value: "logins", label: "Daily Logins" },
  { value: "job_clicks", label: "Job Clicks" },
  { value: "profile_clicks", label: "Profile Clicks" },
];

const DURATION_OPTIONS = [7, 14, 30, 60, 90];

export default function BranchComparisonChart({
  BACKEND_API_URL,
  token,
  email,
  role,
  college_id,
}) {
  const [metric, setMetric] = useState("logins");
  const [duration, setDuration] = useState(30);
  const [series, setSeries] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      try {
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/metrics/${college_id}/branches/comparison?metric=${metric}&duration=${duration}`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email, role }),
            },
          }
        );
        const json = await res.json();
        if (!cancelled) setSeries(json);
      } catch (err) {
        console.error("Failed to load comparison series:", err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [BACKEND_API_URL, token, email, role, college_id, metric, duration]);

  const chartData =
    series?.dates?.map((date, idx) => {
      const row = { date };
      for (const s of series.series) {
        row[s.code] = s.values[idx];
      }
      return row;
    }) || [];

  return (
    <Card className="border-0 shadow-sm mb-4" style={{ borderRadius: 12 }}>
      <Card.Body>
        <div className="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
          <h5 className="mb-0 fw-bold">Branch Comparison</h5>
          <div className="d-flex gap-2 flex-wrap">
            <Form.Select
              size="sm"
              value={metric}
              onChange={(e) => setMetric(e.target.value)}
              style={{ width: 180 }}
            >
              {METRIC_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </Form.Select>
            <Dropdown onSelect={(k) => setDuration(parseInt(k, 10))}>
              <Dropdown.Toggle size="sm" style={{ backgroundColor: "#282E3F", border: "none" }}>
                {duration}d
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
        </div>

        {loading ? (
          <div className="text-center py-4">
            <Spinner animation="border" size="sm" />
          </div>
        ) : !series?.series?.length ? (
          <p className="text-muted text-center py-4 mb-0">
            No branches configured to compare.
          </p>
        ) : (
          <ResponsiveContainer width="100%" height={320}>
            <LineChart data={chartData} margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
              <Tooltip />
              <Legend />
              {series.series.map((s, idx) => (
                <Line
                  key={s.code}
                  dataKey={s.code}
                  name={s.name}
                  type="monotone"
                  stroke={COLORS[idx % COLORS.length]}
                  strokeWidth={2}
                  dot={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        )}
      </Card.Body>
    </Card>
  );
}
