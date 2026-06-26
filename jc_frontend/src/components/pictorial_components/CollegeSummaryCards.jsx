import { useEffect, useState } from "react";
import { Row, Col, Card, Spinner } from "react-bootstrap";
import {
  FaUserGraduate,
  FaUserCheck,
  FaUserClock,
  FaSignInAlt,
  FaMousePointer,
  FaUserFriends,
  FaTrophy,
  FaCodeBranch,
} from "react-icons/fa";
import { apiFetch } from "../../utils/APIFetcher";

function MetricCard(props) {
  const { icon: IconComp, label, value, sub, accent = "#282E3F" } = props;
  return (
    <Card className="border-0 shadow-sm h-100" style={{ borderRadius: 12 }}>
      <Card.Body className="d-flex align-items-center">
        <div
          className="d-flex align-items-center justify-content-center me-3"
          style={{
            width: 48,
            height: 48,
            borderRadius: 12,
            backgroundColor: `${accent}15`,
            color: accent,
            fontSize: 22,
          }}
        >
          <IconComp />
        </div>
        <div className="flex-grow-1">
          <div className="text-muted small text-uppercase fw-semibold" style={{ letterSpacing: 0.4 }}>
            {label}
          </div>
          <div className="fs-3 fw-bold lh-1">{value ?? "—"}</div>
          {sub && <div className="text-muted small mt-1">{sub}</div>}
        </div>
      </Card.Body>
    </Card>
  );
}

export default function CollegeSummaryCards({ BACKEND_API_URL, token, email, role, college_id }) {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/metrics/${college_id}/summary`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email, role }),
            },
          }
        );
        const data = await res.json();
        if (!cancelled) setSummary(data);
      } catch (err) {
        console.error("Failed to load summary:", err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [BACKEND_API_URL, token, email, role, college_id]);

  if (loading) {
    return (
      <div className="text-center py-4">
        <Spinner animation="border" />
      </div>
    );
  }
  if (!summary) return null;

  return (
    <Row className="g-3 mb-4">
      <Col md={6} lg={3}>
        <MetricCard
          icon={FaUserGraduate}
          label="Total Students"
          value={summary.students.total.toLocaleString()}
          sub={`${summary.branches_count} branches`}
        />
      </Col>
      <Col md={6} lg={3}>
        <MetricCard
          icon={FaUserCheck}
          label="Verified"
          value={summary.students.verified.toLocaleString()}
          sub={`${summary.students.pending_verification} pending`}
          accent="#198754"
        />
      </Col>
      <Col md={6} lg={3}>
        <MetricCard
          icon={FaSignInAlt}
          label="Logins Today"
          value={summary.logins_today.toLocaleString()}
          sub={`${summary.engagement_30d.logins.toLocaleString()} in last 30d`}
          accent="#458ED9"
        />
      </Col>
      <Col md={6} lg={3}>
        <MetricCard
          icon={FaTrophy}
          label="Placement Rate"
          value={`${summary.placement_rate ?? 0}%`}
          sub={`${summary.placement?.placed ?? 0} placed · ${summary.placement?.offered ?? 0} offered`}
          accent="#DEDA6A"
        />
      </Col>
      <Col md={6} lg={3}>
        <MetricCard
          icon={FaMousePointer}
          label="Job Clicks (30d)"
          value={summary.engagement_30d.job_clicks.toLocaleString()}
          accent="#0d6efd"
        />
      </Col>
      <Col md={6} lg={3}>
        <MetricCard
          icon={FaUserFriends}
          label="Profile Clicks (30d)"
          value={summary.engagement_30d.profile_clicks.toLocaleString()}
          accent="#6f42c1"
        />
      </Col>
      <Col md={6} lg={3}>
        <MetricCard
          icon={FaUserClock}
          label="Interviewing"
          value={(summary.placement?.interviewing ?? 0).toLocaleString()}
          accent="#fd7e14"
        />
      </Col>
      <Col md={6} lg={3}>
        <MetricCard
          icon={FaCodeBranch}
          label="Branches"
          value={summary.branches_count}
          accent="#20c997"
        />
      </Col>
    </Row>
  );
}
