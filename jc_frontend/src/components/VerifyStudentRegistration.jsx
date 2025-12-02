import { useEffect, useState, useRef, useCallback, lazy } from "react";
import { Button, Badge, Collapse, Spinner } from "react-bootstrap";
import { FaTimes, FaCheck } from "react-icons/fa";
import { getExperienceLabelById } from "../utils/Helpers";
import { apiFetch } from "../utils/APIFetcher";

const NoPermission = lazy(() => import("./NoPermission"));

export default function VerifyStudentRegistration({
  token,
  BACKEND_API_URL,
  email,
  role,
  user_permissions,
  no_permission_callback
}) {
  const [pendingStudents, setPendingStudents] = useState([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(false);
  const [openId, setOpenId] = useState(null);

  const observer = useRef();

  const lastPendingStudentRef = useCallback(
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
    setPendingStudents([]);
    setPage(1);
    setHasMore(true);
  }, [email, role]);

  useEffect(() => {
    const fetchPendingStudents = async () => {
      if(!user_permissions.includes("verify_student_registrations")){
        return;
      }
      setLoading(true);
      try {
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/students/pending-verification?page=${page}&limit=10`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email: email, role: role }),
            },
          }
        );
        if (res.ok) {
          const data = await res.json();

          setPendingStudents(
            (prev) =>
              page === 1
                ? data.pendingStudents
                : [...prev, ...data.pendingStudents] // reset for page 1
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

    fetchPendingStudents();
  }, [page, token, BACKEND_API_URL, email, role]);

  const updateRegistration = async (student, isAccepted) => {
    try {
      const res = await apiFetch(`${BACKEND_API_URL}/api/students/${student._id}/verify`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
          Key: JSON.stringify({ email: email, role: role }),
        },
        body: JSON.stringify({
          isAccepted: isAccepted,
        }),
      });

      if (res.ok) {
        setPendingStudents((prev) => prev.filter((a) => a._id !== student._id));
      } else {
        console.error("Failed to verify student");
      }
    } catch (err) {
      console.error(err);
    }
  };

  if (!user_permissions.includes("verify_student_registrations")) {
    return <NoPermission action={no_permission_callback} params={""} />;
  }

  return (
    <div>
      <div className="w-100 border rounded shadow-sm p-2 text-white mb-3" style={{ backgroundColor: '#282E3F' }}>
        <h4 className="mb-0" style={{ textAlign: "center" }}>
          Students pending Verification
        </h4>
      </div>

      {pendingStudents.map((student, index) => {
        const isLast = index === pendingStudents.length - 1;
        return (
          <div
            key={`${student._id}-${index}`}
            ref={isLast ? lastPendingStudentRef : null}
            className="border rounded mb-3 p-3"
            style={{ backgroundColor: "#EBECF2" }}
          >
            <div key={student._id}>
              <div
                className="d-flex justify-content-between align-items-center"
                style={{ cursor: "pointer" }}
                onClick={() =>
                  setOpenId(openId === student._id ? null : student._id)
                }
              >
                <h5 className="mb-0">{student.name}</h5>
                <Badge bg="secondary" className="ms-2">
                  {getExperienceLabelById(student.experience_level)}
                </Badge>
              </div>

              <Collapse in={openId === student._id}>
                <div className="mt-3">
                  <p>
                    <strong>Email:</strong> {student.email}
                  </p>
                  <p>
                    <strong>LinkedIn:</strong>{" "}
                    <a
                      href={student.linkedin_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-decoration-none"
                    >
                      {student.linkedin_url}
                    </a>
                  </p>
                  <p>
                    <strong>Portfolio:</strong>{" "}
                    <a
                      href={student.portfolio_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-decoration-none"
                    >
                      {student.portfolio_url}
                    </a>
                  </p>
                  <p>
                    <strong>Graduation Year:</strong> {student.graduation_year}
                  </p>

                  <div className="d-flex justify-content-end gap-2 mt-3">
                    <Button
                      variant="success"
                      onClick={() => updateRegistration(student, true)}
                    >
                      <FaCheck className="me-1" /> Accept
                    </Button>
                    <Button
                      variant="danger"
                      onClick={() => updateRegistration(student, false)}
                    >
                      <FaTimes className="me-1" /> Reject
                    </Button>
                  </div>
                </div>
              </Collapse>
            </div>
          </div>
        );
      })}

      {loading && (
        <div className="text-center">
          <Spinner animation="border" />
        </div>
      )}
      {!hasMore && !loading && (
        <p className="text-center">No more students pending for verification</p>
      )}
    </div>
  );
}
