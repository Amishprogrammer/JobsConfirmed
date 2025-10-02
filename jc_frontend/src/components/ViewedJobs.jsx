import React, { useEffect, useState, useRef, useCallback } from "react";
import { Button, Badge, Collapse, Spinner } from "react-bootstrap";
import { formatDateTime } from "../utils/DateTimeFormatter";
import { getExperienceLabel } from "../utils/Helpers";

export default function ViewedJobs({
  token,
  BACKEND_API_URL,
  email,
  role,
}) {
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
          `${BACKEND_API_URL}/api/viewed-jobs/${email}?page=${page}&limit=10`,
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
            (prev) => (page === 1 ? data.viewedJobs : [...prev, ...data.viewedJobs]) // reset for page 1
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

  return (
    <div>
      <h4 className="mb-3">Viewed Jobs</h4>

      {viewedJobs.map((viewedJob, index) => {
        const isLast = index === viewedJobs.length - 1;
        return (
          <div
            key={`${viewedJob._id}-${index}`}
            ref={isLast ? lastViewedJobRef : null}
            className="border rounded mb-3 p-3"
          >
            <div
              className="d-flex flex-wrap justify-content-between align-items-center"
              style={{ cursor: "pointer" }}
              onClick={() => setOpenId(openId === viewedJob._id ? null : viewedJob._id)}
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
              <div className="mt-3">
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
      {!hasMore && !loading && <p className="text-center">No more alerts</p>}
    </div>
  );
}
