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
    <div className="d-flex flex-wrap w-100 gap-3 pt-3">
      <div className="d-flex flex-wrap w-100 gap-2 mb-3">
        <Button
          variant="dark"
          className="d-flex align-items-center"
          onClick={() => {
            setAlertsFilters({
              platform: "",
              experience: "",
              duration: "",
            });
            onBackClick();
          }}
        >
          <FaArrowLeft className="me-2" /> Back
        </Button>

        <AlertsFilter
          BACKEND_API_URL={BACKEND_API_URL}
          setAlertsFilters={setAlertsFilters}
          alertsFilters={alertsFilters}
        />
      </div>
      <div className="d-flex flex-wrap w-100 gap-2 mb-3">
        <AlertMetricCard
          BACKEND_API_URL={BACKEND_API_URL}
          keywordId={keywordId}
          role={role}
          email={email}
          token={token}
          setAlertsFilters={setAlertsFilters}
        />
      </div>

      <div className="d-flex flex-wrap w-100 border rounded shadow-sm p-2 bg-dark text-white mb-3">
        <h4 className="mb-0" style={{ width: "100%", textAlign: "center" }}>
          Job Alerts for {formatKeyword(keyword)}
        </h4>
      </div>

      <div className="d-flex flex-wrap w-100 gap-2 mb-3">
        {alerts.map((alert, index) => {
          const isLast = index === alerts.length - 1;
          return (
            <div
              key={`${alert._id}-${index}`}
              ref={isLast ? lastAlertRef : null}
              className="d-flex flex-wrap w-100 border rounded mb-3 p-3"
            >
              <div
                className="d-flex flex-wrap w-100 justify-content-between align-items-center"
                style={{ cursor: "pointer" }}
                onClick={() =>
                  setOpenId(openId === alert._id ? null : alert._id)
                }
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
                    className="btn btn-light position-absolute top-0 end-0 p-2"
                    onClick={() => handleBookmark(alert)}
                    style={{
                      background: "transparent",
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
                  <p>
                    <strong>Posted On:</strong>{" "}
                    {formatDateTime(alert.job.time_posted)}
                  </p>
                </div>
              </Collapse>
            </div>
          );
        })}
      </div>

      {loading && (
        <div style={{ width: "100%", textAlign: "center" }}>
          <Spinner animation="border" />
        </div>
      )}
      {!hasMore && !loading && (
        <div style={{ width: "100%", textAlign: "center" }}>No more alerts</div>
      )}
    </div>
  );
}
