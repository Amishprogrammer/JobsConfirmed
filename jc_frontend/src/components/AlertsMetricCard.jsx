import { useEffect, useState } from "react";
import { Spinner } from "react-bootstrap";

export default function AlertMetricCard({
  BACKEND_API_URL,
  keywordId,
  role,
  email,
  token,
  setAlertsFilters,
}) {
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [linkedInClicked, setLinkedInClicked] = useState(false);
  const [instahyreClicked, setInstahyreClicked] = useState(false);
  const [indeedClicked, setIndeedClicked] = useState(false);
  const [todaysClicked, setTodaysClicked] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(false);
    fetch(`${BACKEND_API_URL}/api/metrics/${keywordId}`, {
      headers: {
        Authorization: `Bearer ${token}`,
        Key: JSON.stringify({ email: email, role: role }),
      },
    })
      .then(async (res) => {
        if (!res.ok) throw new Error(`Metrics request failed (${res.status})`);
        return res.json();
      })
      .then((data) => {
        if (cancelled) return;
        setMetrics(data);
        setLoading(false);
      })
      .catch((err) => {
        if (cancelled) return;
        console.error("Failed to load metrics", err);
        setError(true);
        setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [keywordId, BACKEND_API_URL, token, email, role]);

  if (loading) {
    return (
      <div className="text-center my-5">
        <Spinner animation="border" role="status" />
      </div>
    );
  }

  if (error || !metrics) {
    return (
      <div className="text-center text-muted small mb-3">
        Metrics are unavailable right now.
      </div>
    );
  }

  const setLinkedInClickedWrapper = (value) => {
    if (indeedClicked) setIndeedClicked(false);
    if (instahyreClicked) setInstahyreClicked(false);
    if (todaysClicked) setTodaysClicked(false);
    setLinkedInClicked(value);
    setAlertsFilters({
      platform: value ? "LinkedIn" : "",
      experience: "",
      duration: value ? "1hr" : "",
    });
  };

  const setInstahyreClickedWrapper = (value) => {
    if (linkedInClicked) setLinkedInClicked(false);
    if (indeedClicked) setIndeedClicked(false);
    if (todaysClicked) setTodaysClicked(false);
    setInstahyreClicked(value);
    setAlertsFilters({
      platform: value ? "Instahyre" : "",
      experience: "",
      duration: value ? "1hr" : "",
    });
  };

  const setIndeedClickedWrapper = (value) => {
    if (linkedInClicked) setLinkedInClicked(false);
    if (instahyreClicked) setInstahyreClicked(false);
    if (todaysClicked) setTodaysClicked(false);
    setIndeedClicked(value);
    setAlertsFilters({
      platform: value ? "Indeed" : "",
      experience: "",
      duration: value ? "1hr" : "",
    });
  };

  const setTodaysClickedWrapper = (value) => {
    if (linkedInClicked) setLinkedInClicked(false);
    if (instahyreClicked) setInstahyreClicked(false);
    if (indeedClicked) setIndeedClicked(false);

    setTodaysClicked(value);
    setAlertsFilters({
      platform: "",
      experience: "",
      duration: value ? "24hr" : "",
    });
  };

  return (
    <div className="d-flex gap-3 mb-3">
      <div
        className={
          "text-center " +
          (linkedInClicked ? "border border-dark" : "border") +
          " rounded p-2"
        }
        onClick={() => setLinkedInClickedWrapper(!linkedInClicked)}
        style={{ backgroundColor: "#EBECF2" }}

      >
        <div className="fw-bold text-primary">LinkedIn</div>
        <div>Last 1h</div>
        <div className="fw-bold">{metrics.linkedinAlerts}</div>
      </div>

      <div
        className={
          "text-center " +
          (instahyreClicked ? "border border-dark" : "border") +
          " rounded p-2"
        }
        onClick={() => setInstahyreClickedWrapper(!instahyreClicked)}
        style={{ backgroundColor: "#EBECF2" }}
      >
        <div className="fw-bold text-secondary">Instahyre</div>
        <div>Last 1h</div>
        <div className="fw-bold">{metrics.instahyreAlerts}</div>
      </div>

      <div
        className={
          "text-center " +
          (indeedClicked ? "border border-dark" : "border") +
          " rounded p-2"
        }
        onClick={() => setIndeedClickedWrapper(!indeedClicked)}
        style={{ backgroundColor: "#EBECF2" }}
      >
        <div className="fw-bold text-primary">Indeed</div>
        <div>Last 1h</div>
        <div className="fw-bold">{metrics.indeedAlerts}</div>
      </div>

      <div
        className={
          "text-center " +
          (todaysClicked ? "border border-dark" : "border") +
          " rounded p-2"
        }
        onClick={() => setTodaysClickedWrapper(!todaysClicked)}
        style={{ backgroundColor: "#EBECF2" }}
      >
        <div className="fw-bold text-success">Today</div>
        <div>Last 24h</div>
        <div className="fw-bold">{metrics.todaysAlerts}</div>
      </div>
    </div>
  );
}
