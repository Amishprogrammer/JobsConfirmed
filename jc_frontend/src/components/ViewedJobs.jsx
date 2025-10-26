import { useEffect, useState, useRef, useCallback } from "react";
import { Badge, Collapse, Spinner } from "react-bootstrap";
import { formatDateTime } from "../utils/DateTimeFormatter";
import { getExperienceLabel } from "../utils/Helpers";
import { FaBookmark, FaRegBookmark } from "react-icons/fa";

export default function ViewedJobs({ token, BACKEND_API_URL, email, role }) {
  const [viewedJobs, setViewedJobs] = useState([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(false);
  const [openId, setOpenId] = useState(null);

  const observer = useRef();

  const lastViewedJobRef = useCallback(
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
    setViewedJobs([]);
    setPage(1);
    setHasMore(true);
  }, [email, role]);

  useEffect(() => {
    const fetchViewedJobs = async () => {
      setLoading(true);
      try {
        const res = await fetch(
          `${BACKEND_API_URL}/api/viewed-jobs?page=${page}&limit=10`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email: email, role: role }),
            },
          }
        );
        if (res.ok) {
          const data = await res.json();

          setViewedJobs(
            (prev) =>
              page === 1 ? data.viewedJobs : [...prev, ...data.viewedJobs] // reset for page 1
          );

          setHasMore(page < data.totalPages);
        } else {
          console.error("Failed to fetch viewed jobs");
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    fetchViewedJobs();
  }, [page, token, BACKEND_API_URL, email, role]);

  const handleBookmark = async (viewedJob) => {
    try {
      if (viewedJob.isBookmarked) {
        const res = await fetch(
          `/api/job-alerts/${viewedJob.jobAlertId._id}/unbookmark`,
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email: email, role: role }),
            },
            body: JSON.stringify({
              jobId: viewedJob.jobId._id,
              collegeId: localStorage.getItem("college_id"),
              email: email,
            }),
          }
        );

        if (res.ok) {
          setViewedJobs((prev) =>
            prev.map((a) =>
              a._id === viewedJob._id ? { ...a, isBookmarked: false } : a
            )
          );
        } else {
          console.error("Failed to unbookmark");
        }
      } else {
        const res = await fetch(
          `/api/job-alerts/${viewedJob.jobAlertId._id}/bookmark`,
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email: email, role: role }),
            },
            body: JSON.stringify({
              jobId: viewedJob.jobId._id,
              collegeId: localStorage.getItem("college_id"),
              email: email,
            }),
          }
        );

        if (res.ok) {
          setViewedJobs((prev) =>
            prev.map((a) =>
              a._id === viewedJob._id ? { ...a, isBookmarked: true } : a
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
      <div className="w-100 border rounded shadow-sm p-2 text-white" style={{ backgroundColor: '#282E3F' }}>
        <h4 className="mb-0" style={{ textAlign: "center" }}>
          Viewed Jobs
        </h4>
      </div>

      {viewedJobs.map((viewedJob, index) => {
        const isLast = index === viewedJobs.length - 1;
        return (
          <div
            key={`${viewedJob._id}-${index}`}
            ref={isLast ? lastViewedJobRef : null}
            className="border rounded mb-3 p-3 mt-3"
            style={{ backgroundColor: "#EBECF2" }}
          >
            <div
              className="d-flex flex-wrap justify-content-between align-items-center"
              style={{ cursor: "pointer" }}
              onClick={() =>
                setOpenId(openId === viewedJob._id ? null : viewedJob._id)
              }
            >
              <h5 className="mb-0">{viewedJob.jobId.job_title}</h5>
              <div className="justify-content-right">
                <Badge bg="info" className="m-2">
                  {getExperienceLabel(viewedJob.jobAlertId.experience)}
                </Badge>
                {viewedJob.jobAlertId.ease && (
                  <Badge bg="primary" className="m-2">
                    Easy Apply
                  </Badge>
                )}
              </div>
            </div>

            <Collapse in={openId === viewedJob._id}>
              <div className="mt-3 position-relative">
                <button
                  className="btn btn-light position-absolute top-0 end-0 p-2"
                  onClick={() => handleBookmark(viewedJob)}
                  style={{
                    background: "transparent",
                    border: "none",
                  }}
                >
                  {viewedJob.isBookmarked ? <FaBookmark /> : <FaRegBookmark />}
                </button>
                <p>
                  <strong>Source:</strong> {viewedJob.jobId.source}
                </p>
                <p>
                  <strong>Company:</strong> {viewedJob.jobId.company}
                </p>
                <p>
                  <strong>Location:</strong> {viewedJob.jobId.location}
                </p>
                <p>
                  <strong>Job Link:</strong>{" "}
                  <a
                    href={viewedJob.jobId.job_link}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-decoration-none"
                  >
                    View Job
                  </a>
                </p>
                <p>
                  <strong>Posted On:</strong>{" "}
                  {formatDateTime(viewedJob.jobId.time_posted)}
                </p>
                <p>
                  <strong>Viewed On:</strong>{" "}
                  {formatDateTime(viewedJob.clickedAt)}
                </p>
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
      {!hasMore && !loading && (
        <p className="text-center mt-3">No more viewed jobs</p>
      )}
    </div>
  );
}
