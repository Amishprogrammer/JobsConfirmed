import { useState, useEffect } from "react";
import { Badge, Button, Form, Spinner } from "react-bootstrap";
import { FaArrowLeft } from "react-icons/fa";
import { getExperienceLabel } from "../utils/Helpers";

export default function StudentManagement({
  onBack,
  token,
  BACKEND_API_URL,
  email,
  role,
}) {
  const [students, setStudents] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [loadingStudents, setLoadingStudents] = useState(false);
  const [selectedStudent, setSelectedStudent] = useState(null);
  const [selectedStudentDetails, setSelectedStudentDetails] = useState(null);

  useEffect(() => {
    const delayDebounce = setTimeout(() => {
      if (searchTerm.length >= 3) {
        fetchStudents(searchTerm);
      } else {
        setStudents([]);
      }
    }, 1000);

    return () => clearTimeout(delayDebounce);
  }, [searchTerm]);

  const onlyKeepSelectedStudent = (student) => {
    setStudents([student]);
  };

  const fetchStudents = async (term) => {
    try {
      setLoadingStudents(true);
      setSelectedStudent(null);
      setSelectedStudentDetails(null);
      const res = await fetch(
        `${BACKEND_API_URL}/api/students/search?searchTerm=${term}`,
        {
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
        }
      );
      const data = await res.json();
      setStudents(data);
    } catch (err) {
      console.error("Error fetching students:", err);
    } finally {
      setLoadingStudents(false);
    }
  };

  const fetchSelectedStudentDetails = async (studentId) => {
    try {
      const res = await fetch(
        `${BACKEND_API_URL}/api/students/college-search/${studentId}`,
        {
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
        }
      );
      const data = await res.json();
      setSelectedStudentDetails(data);
    } catch (err) {
      console.error("Error fetching student details:", err);
    }
  };

  return (
    <>
      <Button variant="dark" onClick={onBack} className="mb-3">
        <FaArrowLeft className="me-2" /> Back
      </Button>
      <Form.Control
        type="text"
        placeholder="Search for students... Type at least 3 characters..."
        value={searchTerm}
        onChange={(e) => {
          setStudents([]);
          setSearchTerm(e.target.value);
        }}
        className="w-100 mb-3 text-center"
      />

      {/* Students List */}
      <div className="d-flex flex-wrap justify-content-center">
        {loadingStudents && (
          <Spinner
            animation="border"
            className="d-flex flex-wrap justify-content-center"
          />
        )}
      </div>
      {students && students.length === 0 && searchTerm.length >= 3 && (
        <div className="w-100 border rounded shadow-sm bg-dark text-white mb-2 p-2">
          <h6 className="mb-0" style={{ textAlign: "center" }}>
            No students found
          </h6>
        </div>
      )}
      {students && students.length > 0 && searchTerm.length >= 3 && (
        <div className="w-100 border rounded shadow-sm bg-dark text-white mb-2 p-2">
          <h6 className="mb-0" style={{ textAlign: "center" }}>
            Here are your search results
          </h6>
        </div>
      )}
      {students.map((student) => {
        return (
          <div key={student._id} className="border rounded mb-3 p-3">
            <div
              className="d-flex flex-wrap justify-content-between align-items-center"
              style={{ cursor: "pointer" }}
              onClick={() => {
                setSelectedStudent(student);
                onlyKeepSelectedStudent(student);
                fetchSelectedStudentDetails(student._id);
              }}
            >
              <div>
                <h6 className="mb-0">{student.name}</h6>
                <small className="text-muted">{student.email}</small>
                {student.isVerified ? (
                  <Badge
                    bg={student.isBlocked ? "danger" : "success"}
                    className="ms-2"
                  >
                    {student.isBlocked ? "Blocked" : "Active"}
                  </Badge>
                ) : (
                  <Badge bg="danger" className="ms-2">
                    Unverified
                  </Badge>
                )}
              </div>
            </div>
          </div>
        );
      })}
      {selectedStudent && selectedStudentDetails && (
        <div className="w-100 border rounded shadow-sm p-3">
          <div className="w-100 border rounded shadow-sm p-2 bg-dark text-white mb-3">
            <h4 className="mb-0" style={{ textAlign: "center" }}>
              Student Details
            </h4>
          </div>{" "}
          <hr />
          <p>
            <strong>Name:</strong> {selectedStudentDetails.name}
          </p>
          <p>
            <strong>Email:</strong> {selectedStudentDetails.email}
          </p>
          <p>
            <strong>Experience Level:</strong>{" "}
            {getExperienceLabel(selectedStudentDetails.experience_level)}
          </p>
          <p>
            <strong>LinkedIn:</strong>{" "}
            <a
              href={selectedStudentDetails.linkedin_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-decoration-none"
            >
              {selectedStudentDetails.linkedin_url}
            </a>
          </p>
          <p>
            <strong>Portfolio:</strong>{" "}
            <a
              href={selectedStudentDetails.portfolio_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-decoration-none"
            >
              {selectedStudentDetails.portfolio_url}
            </a>
          </p>
          <hr />
          <p>
            <strong>Current Status</strong>
            {selectedStudentDetails.isVerified ? (
              <Badge
                bg={selectedStudentDetails.isBlocked ? "danger" : "success"}
                className="ms-2"
              >
                {selectedStudentDetails.isBlocked ? (
                  <span>
                    <small>
                      Blocked - {selectedStudentDetails.name} is blocked for
                      login, unblock to allow login.
                    </small>
                  </span>
                ) : (
                  <span>
                    <small>
                      Active - {selectedStudentDetails.name} is active and can
                      log in.
                    </small>
                  </span>
                )}
              </Badge>
            ) : (
              <Badge bg="danger" className="ms-2">
                <small>
                  Unverified - {selectedStudentDetails.name} is unverified and
                  cannot log in. Go to Verification Requests to verify.
                </small>
              </Badge>
            )}
          </p>
          <p>
            <strong>Total Subscribed Keywords</strong>
            <Badge
              bg={
                selectedStudentDetails.subscribed_keywords.length > 0
                  ? "success"
                  : "warning"
              }
              className="ms-2"
            >
              {selectedStudentDetails.subscribed_keywords.length}
            </Badge>
          </p>
          <hr />
          <div className="w-100 border rounded shadow-sm p-2 bg-dark text-white mb-3">
            <h4 className="mb-0" style={{ textAlign: "center" }}>
              Stats for past month
            </h4>
          </div>
          <hr />
          <p>
            <strong>Total Login Attempts</strong>
            <Badge bg="info" className="ms-2">
              {selectedStudentDetails.stats.total_logins}
            </Badge>
          </p>
          <p>
            <strong>Total Job Clicks</strong>
            <Badge bg="info" className="ms-2">
              {selectedStudentDetails.stats.total_job_clicks}
            </Badge>
          </p>
          <p>
            <strong>Total Profile Views</strong>
            <Badge bg="info" className="ms-2">
              {selectedStudentDetails.stats.total_profile_views}
            </Badge>
          </p>
        </div>
      )}
    </>
  );
}
