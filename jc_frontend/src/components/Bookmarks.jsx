import { useEffect, useState, useRef, useCallback } from "react";
import { Badge, Collapse, Spinner } from "react-bootstrap";
import { formatDateTime } from "../utils/DateTimeFormatter";
import { getExperienceLabel } from "../utils/Helpers";
import { FaBookmark, FaRegBookmark } from "react-icons/fa";
import { lazy } from "react";
import { apiFetch } from "../utils/APIFetcher";

const NoPermission = lazy(() => import("./NoPermission"));

export default function Bookmarks({ token, BACKEND_API_URL, email, role, user_permissions, no_permission_callback }) {
  const [bookmarks, setBookmarks] = useState([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(false);
  const [openId, setOpenId] = useState(null);

  const observer = useRef();

  const lastBookmarkRef = useCallback(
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
    setBookmarks([]);
    setPage(1);
    setHasMore(true);
  }, [email, role]);

  useEffect(() => {
    const fetchBookmarks = async () => {
      if (!user_permissions.includes("view_bookmarks")) {
        return;
      }
      setLoading(true);
      try {
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/bookmarks?page=${page}&limit=10`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email: email, role: role }),
            },
          }
        );
        if (res.ok) {
          const data = await res.json();

          setBookmarks(
            (prev) =>
              page === 1 ? data.bookmarks : [...prev, ...data.bookmarks] // reset for page 1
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

    fetchBookmarks();
  }, [page, token, BACKEND_API_URL, email, role]);

  const handleBookmark = async (bookmark) => {
    try {
      const res = await apiFetch(
        `${BACKEND_API_URL}/api/job-alerts/${bookmark.jobAlert._id}/unbookmark`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
        }
      );

      if (res.ok) {
        setBookmarks((prev) => prev.filter((a) => a._id !== bookmark._id));
      } else {
        console.error("Failed to unbookmark");
      }
    } catch (err) {
      console.error(err);
    }
  };

  if (!user_permissions.includes("view_bookmarks")) {
    return <NoPermission action={no_permission_callback} params={""} />;
  }

  return (
    <div>
      <div className="w-100 border rounded shadow-sm p-2 text-white" style={{ backgroundColor: '#282E3F' }}>
        <h4 className="mb-0" style={{ textAlign: "center" }}>
          Bookmarked Jobs
        </h4>
      </div>

      {bookmarks.map((bookmark, index) => {
        const isLast = index === bookmarks.length - 1;
        return (
          <div
            key={`${bookmark._id}-${index}`}
            ref={isLast ? lastBookmarkRef : null}
            className="border rounded mb-3 p-3 mt-3"
            style={{ backgroundColor: "#EBECF2" }}
          >
            <div
              className="d-flex flex-wrap justify-content-between align-items-center"
              style={{ cursor: "pointer" }}
              onClick={() =>
                setOpenId(openId === bookmark._id ? null : bookmark._id)
              }
            >
              <h5 className="mb-0">{bookmark.job.job_title}</h5>
              <div className="justify-content-right">
                <Badge bg="info" className="m-2">
                  {getExperienceLabel(bookmark.jobAlert.experience)}
                </Badge>
                {bookmark.jobAlert.ease && (
                  <Badge bg="primary" className="m-2">
                    Easy Apply
                  </Badge>
                )}
              </div>
            </div>

            <Collapse in={openId === bookmark._id}>
              <div className="mt-3 position-relative">
                <button
                  className="btn btn-light position-absolute top-0 end-0 p-2"
                  onClick={() => handleBookmark(bookmark)}
                  style={{
                    background: "transparent",
                    border: "none",
                  }}
                >
                  {bookmark.isBookmarked ? <FaBookmark /> : <FaRegBookmark />}
                </button>
                <p>
                  <strong>Source:</strong> {bookmark.job.source}
                </p>
                <p>
                  <strong>Company:</strong> {bookmark.job.company}
                </p>
                <p>
                  <strong>Location:</strong> {bookmark.job.location}
                </p>
                <p>
                  <strong>Job Link:</strong>{" "}
                  <a
                    href={bookmark.job.job_link}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-decoration-none"
                  >
                    View Job
                  </a>
                </p>
                <p>
                  <strong>Posted On:</strong>{" "}
                  {formatDateTime(bookmark.job.time_posted)}
                </p>
                <p>
                  <strong>Bookmarked On:</strong>{" "}
                  {formatDateTime(bookmark.bookmarkedAt)}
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
      {!hasMore && !loading && <p className="text-center mt-3">No more bookmarks</p>}
    </div>
  );
}
