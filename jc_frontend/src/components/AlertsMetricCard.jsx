import React, { useEffect, useState } from "react";
import { Container, Row, Col, Card, Spinner } from "react-bootstrap";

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
  const [linkedInClicked, setLinkedInClicked] = useState(false);
  const [instahyreClicked, setInstahyreClicked] = useState(false);
  const [todaysClicked, setTodaysClicked] = useState(false);
  const [filters, setFilters] = useState({
    platform: "",
    experience: "",
    duration: "",
  });

  useEffect(() => {
    fetch(`${BACKEND_API_URL}/api/metrics/${keywordId}`, {
      headers: {
        Authorization: `Bearer ${token}`,
        Key: JSON.stringify({ email: email, role: role }),
      },
    })
      .then((res) => res.json())
      .then((data) => {
        setMetrics(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error("Failed to load metrics", err);
        setLoading(false);
      });
  }, [keywordId]);

  if (loading) {
    return (
      <div className="text-center my-5">
        <Spinner animation="border" role="status" />
      </div>
    );
  }

  const setLinkedInClickedWrapper = (value) => {
    if (instahyreClicked) setInstahyreClicked(false);
    if (todaysClicked) setTodaysClicked(false);
    setLinkedInClicked(value);
    setFilters({ platform: value ? "LinkedIn" : "", experience: "", duration: value ? "1hr" : "" });
    setAlertsFilters({ platform: value ? "LinkedIn" : "", experience: "", duration: value ? "1hr" : "" });
  };

  const setInstahyreClickedWrapper = (value) => {
    if (linkedInClicked) setLinkedInClicked(false);
    if (todaysClicked) setTodaysClicked(false);
    setInstahyreClicked(value);
    setFilters({ platform: value ? "Instahyre" : "", experience: "", duration: value ? "1hr" : "" });
    setAlertsFilters({ platform: value ? "Instahyre" : "", experience: "", duration: value ? "1hr" : "" });
  };

  const setTodaysClickedWrapper = (value) => {
    if (linkedInClicked) setLinkedInClicked(false);
    if (instahyreClicked) setInstahyreClicked(false);
    setTodaysClicked(value);
    setFilters({ platform: "", experience: "", duration: value ? "24hr" : "" });
    setAlertsFilters({ platform: "", experience: "", duration: value ? "24hr" : "" });
  };

  return (
    <div className="d-flex gap-2 mb-3">
      <div
        className={
          "text-center bg-light " +
          (linkedInClicked ? "border border-dark" : "border") +
          " rounded p-2"
        }
        onClick={() => setLinkedInClickedWrapper(!linkedInClicked)}
      >
        <div className="fw-bold text-primary">LinkedIn</div>
        <div>Last 1h</div>
        <div className="fw-bold">{metrics.linkedinAlerts}</div>
      </div>

      <div
        className={
          "text-center bg-light " +
          (instahyreClicked ? "border border-dark" : "border") +
          " rounded p-2"
        }
        onClick={() => setInstahyreClickedWrapper(!instahyreClicked)}
      >
        <div className="fw-bold text-secondary">Instahyre</div>
        <div>Last 1h</div>
        <div className="fw-bold">{metrics.instahyreAlerts}</div>
      </div>

      <div
        className={
          "text-center bg-light " +
          (todaysClicked ? "border border-dark" : "border") +
          " rounded p-2"
        }
        onClick={() => setTodaysClickedWrapper(!todaysClicked)}
      >
        <div className="fw-bold text-success">Today</div>
        <div>Last 24h</div>
        <div className="fw-bold">{metrics.todaysAlerts}</div>
      </div>
    </div>
  );
}
