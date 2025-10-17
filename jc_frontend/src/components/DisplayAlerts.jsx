import { useEffect, useState, useRef, useCallback } from "react";
import { lazy } from "react";
import { Button, Badge, Collapse, Spinner } from "react-bootstrap";
import { FaArrowLeft, FaBookmark, FaRegBookmark } from "react-icons/fa";
import { formatKeyword } from "../utils/KeywordFormatter";
import { formatDateTime } from "../utils/DateTimeFormatter";
import { getExperienceLabel } from "../utils/Helpers";
const AlertsFilter = lazy(() => import("./AlertsFilter"));
const AlertMetricCard = lazy(() => import("./AlertsMetricCard"));

export default function DisplayAlerts({
  token,
  keywordId,
  keyword,
  onBackClick,
  BACKEND_API_URL,
  email,
  role,
}) {
  const [alerts, setAlerts] = useState([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(false);
  const [openId, setOpenId] = useState(null);
  const [alertsFilters, setAlertsFilters] = useState({
    platform: "",
    experience: "",
    duration: "",
  });
  const [totalAlerts, setTotalAlerts] = useState(null);
  const [totalPages, setTotalPages] = useState(null);

  const observer = useRef();

  const lastAlertRef = useCallback(
    (node) => {
      if (loading) return;
      if (observer.current) observer.current.disconnect();
      observer.current = new IntersectionObserver((entries) => {
        if (entries[0].isIntersecting && hasMore) {
          setPage((prevPage) => prevPage + 1);
        }
      });
      if (node) observer.current.observe(node);
    },
    [loading, hasMore]
  );

  useEffect(() => {
    setAlerts([]);
    setPage(1);
    setHasMore(true);
    setTotalAlerts(null);
    setTotalPages(null);
  }, [keywordId, alertsFilters]);

  useEffect(() => {
    const fetchAlerts = async () => {
      setLoading(true);
      try {
        const queryParams = new URLSearchParams();
        if (alertsFilters.platform)
          queryParams.append("platform", alertsFilters.platform);
        if (alertsFilters.experience)
          queryParams.append("experience", alertsFilters.experience);
        if (alertsFilters.duration)
          queryParams.append("duration", alertsFilters.duration);
        if (totalAlerts !== null) queryParams.append("totalAlerts", totalAlerts);
        if (totalPages !== null) queryParams.append("totalPages", totalPages);

        queryParams.append("page", page);
        queryParams.append("limit", 10);
        const res = await fetch(
          `${BACKEND_API_URL}/api/job-alerts/${keywordId}?${queryParams.toString()}`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email: email, role: role }),
            },
          }
        );
        if (res.ok) {
          const data = await res.json();

          setAlerts(
            (prev) => (page === 1 ? data.alerts : [...prev, ...data.alerts]) // reset for page 1
          );
          setTotalAlerts(data.total);
          setTotalPages(data.totalPages);
          setHasMore(page < data.totalPages);
        } else {
          console.error("Failed to fetch alerts");
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    if (keywordId) fetchAlerts();
  }, [keywordId, page, token, BACKEND_API_URL, alertsFilters]);

  const handleJobClick = async (alert) => {
    try {
      await fetch(`/api/job-alerts/${alert._id}/click`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
          Key: JSON.stringify({ email: email, role: role }),
        },
        body: JSON.stringify({
          jobId: alert.job._id,
          jobAlertId: alert._id,
          collegeId: localStorage.getItem("college_id"),
          email: email,
        }),
      });

      window.open(alert.job.job_link, "_blank", "noopener,noreferrer");
    } catch (error) {
      console.error("Error saving job click:", error);
      window.open(alert.job.job_link, "_blank", "noopener,noreferrer");
    }
  };

  const handleBookmark = async (alert) => {
    try {
      if (alert.isBookmarked) {
        const res = await fetch(`/api/job-alerts/${alert._id}/unbookmark`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
          body: JSON.stringify({
            jobId: alert.job._id,
            jobAlertId: alert._id,
            collegeId: localStorage.getItem("college_id"),
            email: email,
          }),
        });

        if (res.ok) {
          setAlerts((prev) =>
            prev.map((a) =>
              a._id === alert._id ? { ...a, isBookmarked: false } : a
            )
          );
        } else {
          console.error("Failed to unbookmark");
        }
      } else {
        const res = await fetch(`/api/job-alerts/${alert._id}/bookmark`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
          body: JSON.stringify({
            jobId: alert.job._id,
            collegeId: localStorage.getItem("college_id"),
            email: email,
          }),
        });

        if (res.ok) {
          setAlerts((prev) =>
            prev.map((a) =>
              a._id === alert._id ? { ...a, isBookmarked: true } : a
            )
          );
        } else {
          console.error("Failed to bookmark");
        }
      }
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div>
      {/* Back button */}
      <div className="d-flex gap-2 mb-3">
        {/* Back Button */}
        <Button
          className="d-flex align-items-center"
          onClick={() => {
            setAlertsFilters({
              platform: "",
              experience: "",
              duration: "",
            });
            onBackClick();
          }}
          style={{ backgroundColor: '#282E3F', border: 'none' }}
        >
          <FaArrowLeft className="me-2" /> Back
        </Button>

        {/* Filter Button */}
        <AlertsFilter
          BACKEND_API_URL={BACKEND_API_URL}
          setAlertsFilters={setAlertsFilters}
          alertsFilters={alertsFilters}
        />
      </div>

      <AlertMetricCard
        BACKEND_API_URL={BACKEND_API_URL}
        keywordId={keywordId}
        role={role}
        email={email}
        token={token}
        setAlertsFilters={setAlertsFilters}
        alertsFilters={alertsFilters}
      />

      <div className="w-100 border rounded shadow-sm p-2 text-white mb-3" style={{ backgroundColor: "#282E3F" }}>
        <h4 className="mb-0" style={{ textAlign: "center" }}>
          Job Alerts for {formatKeyword(keyword)}
        </h4>
      </div>

      {alerts.map((alert, index) => {
        const isLast = index === alerts.length - 1;
        return (
          <div
            key={`${alert._id}-${index}`}
            ref={isLast ? lastAlertRef : null}
            className="border rounded mb-3 p-3"
            style={{ backgroundColor: "#EBECF2" }}
          >
            <div
              className="d-flex flex-wrap justify-content-between align-items-center"
              style={{ cursor: "pointer" }}
              onClick={() => setOpenId(openId === alert._id ? null : alert._id)}
            >
              <h5 className="mb-0">{alert.job.job_title}</h5>
              <div className="justify-content-right">
                <Badge bg="info" className="m-2">
                  {getExperienceLabel(alert.experience)}
                </Badge>
                {alert.ease && (
                  <Badge bg="primary" className="m-2">
                    Easy Apply
                  </Badge>
                )}
                {alert.latest && (
                  <Badge bg="success" className="m-2">
                    Latest
                  </Badge>
                )}
              </div>
            </div>

            <Collapse in={openId === alert._id}>
              <div className="mt-3 position-relative">
                <button
                  className="btn position-absolute top-0 end-0 p-2"
                  onClick={() => handleBookmark(alert)}
                  style={{
                    backgroundColor: "#EBECF2",
                    border: "none",
                  }}
                >
                  {alert.isBookmarked ? <FaBookmark /> : <FaRegBookmark />}
                </button>

                <p>
                  <strong>Source:</strong> {alert.job.source}
                </p>
                <p>
                  <strong>Company:</strong> {alert.job.company}
                </p>
                <p>
                  <strong>Location:</strong> {alert.job.location}
                </p>
                <p>
                  <strong>Job Link:</strong>{" "}
                  <button
                    className="btn btn-link text-decoration-none p-0"
                    onClick={() => handleJobClick(alert)}
                  >
                    View Job
                  </button>
                </p>
                {alert.job.time_posted && (
                  <p>
                    <strong>Posted On:</strong>{" "}
                    {formatDateTime(alert.job.time_posted)}
                  </p>
                )}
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
      {!hasMore && !loading && <p className="text-center">No more alerts</p>}
    </div>
  );
}
