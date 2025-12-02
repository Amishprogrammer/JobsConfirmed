import { useState, useEffect } from "react";
import { Badge, Button, Form, Spinner, Modal, Alert } from "react-bootstrap";
import {
  FaArrowLeft,
  FaTimes,
  FaDownload,
  FaUserCheck,
  FaUserLock,
  FaEdit,
} from "react-icons/fa";
import { getExperienceLabelById } from "../utils/Helpers";
import { apiFetch } from "../utils/APIFetcher";

export default function StudentManagement({
  onBack,
  token,
  BACKEND_API_URL,
  email,
  role,
  college_id,
  user_permissions,
}) {
  const [students, setStudents] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [loadingStudents, setLoadingStudents] = useState(false);
  const [selectedStudent, setSelectedStudent] = useState(null);
  const [selectedStudentDetails, setSelectedStudentDetails] = useState(null);
  const [showDetailsModal, setShowDetailsModal] = useState(false);
  const [showCommentsModal, setShowCommentsModal] = useState(false);
  const [showPermissionsModal, setShowPermissionsModal] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [updatedDetails, setUpdatedDetails] = useState({});
  const [comments, setComments] = useState("");
  const [modifiedPermissions, setModifiedPermissions] = useState([]);
  const [allPermissions, setAllPermissions] = useState([]);
  const [showToggleBlockConfirm, setShowToggleBlockConfirm] = useState(false);
  const [updatingPermissions, setUpdatingPermissions] = useState(false);

  useEffect(() => {
    const fetchAllPermissions = async () => {
      try {
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/permissions/get-permissions?role_type=student&permission_type=all`,
          {
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email: email, role: role }),
            },
          }
        );
        const data = await res.json();
        setAllPermissions(data.permissions || []);
      } catch (err) {
        console.error("Error fetching all permissions:", err);
      }
    };

    fetchAllPermissions();
  }, [BACKEND_API_URL, token, email, role]);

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
      const res = await apiFetch(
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
      const res = await apiFetch(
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
      setModifiedPermissions(data.permissions || []);
    } catch (err) {
      console.error("Error fetching student details:", err);
    }
  };

  const handleBlockUnblock = async (student, action) => {
    try {
      const res = await apiFetch(
        `${BACKEND_API_URL}/api/users/${college_id}/${student.user}/toggle-block`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
        }
      );
      const data = await res.json();
      // Update the selected student details to reflect the new block status
      fetchSelectedStudentDetails(student._id);
    } catch (err) {
      console.error("Error fetching student details:", err);
    }
  };

  const toggleBlockUser = async () => {
    setShowToggleBlockConfirm(false);
    handleBlockUnblock(
      selectedStudentDetails,
      selectedStudentDetails.isBlocked ? "unblock" : "block"
    );
  };

  const handleUpdateDetails = async () => {
    try {
      const {
        name: name_up,
        email: email_up,
        portfolio_url: portfolio_url_up,
      } = updatedDetails;
      const {
        name: selected_name,
        email: selected_email,
        portfolio_url: selected_portfolio_url,
      } = selectedStudentDetails;
      if (
        name_up === selected_name &&
        email_up === selected_email &&
        portfolio_url_up === selected_portfolio_url
      ) {
        setError("No changes made to update");
        return;
      }
      const res = await apiFetch(
        `${BACKEND_API_URL}/api/students/${selectedStudent._id}`,
        {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
          body: JSON.stringify(updatedDetails),
        }
      );
      const data = await res.json();
      if (res.ok) {
        setMessage("Student details updated successfully!");
        setError("");
        setSelectedStudentDetails({
          ...selectedStudentDetails,
          ...updatedDetails,
        });
        setSelectedStudent({ ...selectedStudent, ...updatedDetails });
        setUpdatedDetails({});
        setTimeout(() => {
          setShowDetailsModal(false);
          setMessage("");
        }, 1500);
      } else {
        setError(data.message || "Error updating student details");
      }
    } catch (err) {
      console.error("Error updating student details:", err);
    }
  };

  const handleUpdateComments = async () => {
    try {
      const res = await apiFetch(
        `${BACKEND_API_URL}/api/students/${selectedStudent._id}`,
        {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
          body: JSON.stringify(
            comments === "No Previous Comments"
              ? { comments: "" }
              : { comments }
          ),
        }
      );
      const data = await res.json();
      if (res.ok) {
        setSelectedStudentDetails({
          ...selectedStudentDetails,
          comments: comments,
        });
        setComments(comments);
        setTimeout(() => {
          setShowCommentsModal(false);
        }, 1500);
      }
    } catch (err) {
      console.error("Error updating comments:", err);
    }
  };

  const handleUpdatePermissions = async () => {
    setUpdatingPermissions(true);
    try {
      const res = await apiFetch(
        `${BACKEND_API_URL}/api/students/${selectedStudent._id}`,
        {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
          body: JSON.stringify({
            permissions: modifiedPermissions,
          }),
        }
      );
      if (res.ok) {
        setSelectedStudentDetails({
          ...selectedStudentDetails,
          permissions: modifiedPermissions,
        });
        setTimeout(() => {
          setShowPermissionsModal(false);
        }, 1500);
      }
    } catch (err) {
      console.error("Error updating permissions:", err);
    } finally {
      setUpdatingPermissions(false);
    }
  };

  const handleToggle = (key) => {
    if (modifiedPermissions.includes(key)) {
      setModifiedPermissions(
        modifiedPermissions.filter((perm) => perm !== key)
      );
    } else {
      setModifiedPermissions([...modifiedPermissions, key]);
    }
  };

  return (
    <>
      <Button
        onClick={onBack}
        className="mb-3"
        style={{ backgroundColor: "#282E3F", border: "none" }}
      >
        <FaArrowLeft className="me-2" /> Back
      </Button>
      <div
        className="w-100 border rounded shadow-sm p-2 text-white mb-2"
        style={{ backgroundColor: "#282E3F" }}
      >
        <h4 className="mb-0 text-center">Manage Students</h4>
      </div>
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
      {students &&
        students.length === 0 &&
        searchTerm.length >= 3 &&
        !loadingStudents && (
          <div
            className="w-100 border rounded shadow-sm text-white mb-2 p-2"
            style={{ backgroundColor: "#282E3F" }}
          >
            <h6 className="mb-0" style={{ textAlign: "center" }}>
              No students found
            </h6>
          </div>
        )}
      {students && students.length > 0 && searchTerm.length >= 3 && (
        <div
          className="w-100 border rounded shadow-sm text-white mb-2 p-2"
          style={{ backgroundColor: "#282E3F" }}
        >
          <h6 className="mb-0" style={{ textAlign: "center" }}>
            Here are your search results
          </h6>
        </div>
      )}
      {students.map((student) => {
        return (
          <div
            key={student._id}
            className="border rounded mb-3 p-3"
            style={{ backgroundColor: "#EBECF2" }}
          >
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
        <div
          className="w-100 border rounded shadow-sm p-3"
          style={{ backgroundColor: "#EBECF2" }}
        >
          <div
            className="w-100 border rounded shadow-sm p-2 text-white mb-3"
            style={{ backgroundColor: "#282E3F" }}
          >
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
            {getExperienceLabelById(selectedStudentDetails.experience_level)}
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
          <div
            className="w-100 border rounded shadow-sm p-2 text-white mb-3"
            style={{ backgroundColor: "#282E3F" }}
          >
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
          <hr />
          <div
            className="w-100 border rounded shadow-sm p-2 text-white mb-3"
            style={{ backgroundColor: "#282E3F" }}
          >
            <h4 className="mb-0" style={{ textAlign: "center" }}>
              Operations
            </h4>
          </div>
          <hr />
          {selectedStudentDetails.isBlocked ? (
            <Button
              variant="success"
              onClick={() => setShowToggleBlockConfirm(true)}
              className="m-2"
            >
              <FaUserCheck className="me-1" /> Unblock Student
            </Button>
          ) : (
            <Button
              variant="danger"
              onClick={() => setShowToggleBlockConfirm(true)}
              className="m-2"
            >
              <FaUserLock className="me-1" /> Block Student
            </Button>
          )}
          <Modal
            show={showToggleBlockConfirm}
            onHide={() => setShowToggleBlockConfirm(false)}
            centered
            backdrop="static"
          >
            <Modal.Body>
              <div>
                Are you sure you want to{" "}
                {selectedStudentDetails.isBlocked ? "unblock" : "block"}{" "}
                {selectedStudentDetails.name}?
              </div>
              <div className="d-flex justify-content-end gap-2">
                <Button
                  onClick={toggleBlockUser}
                  style={{ backgroundColor: "#282E3F", border: "none" }}
                >
                  Yes
                </Button>
                <Button
                  variant="secondary"
                  onClick={() => setShowToggleBlockConfirm(false)}
                >
                  No
                </Button>
              </div>
            </Modal.Body>
          </Modal>
          <Button
            variant="success"
            onClick={() => {
              setUpdatedDetails({
                name: selectedStudentDetails.name,
                email: selectedStudentDetails.email,
                portfolio_url: selectedStudentDetails.portfolio_url,
              });
              setShowDetailsModal(true);
            }}
            className="m-2"
          >
            <FaEdit className="me-1" /> Edit Student Details
          </Button>
          {showDetailsModal && (
            <Modal
              show={showDetailsModal}
              onHide={() => {
                setShowDetailsModal(false);
                setError("");
                setMessage("");
              }}
              backdrop="static"
              keyboard={false}
              centered
            >
              <Modal.Header>
                <Modal.Title>Edit Student Details</Modal.Title>
                <FaTimes
                  className="ms-auto"
                  style={{ cursor: "pointer" }}
                  onClick={() => {
                    setShowDetailsModal(false);
                    setError("");
                    setMessage("");
                  }}
                />
              </Modal.Header>
              <Modal.Body>
                {error && <Alert variant="danger">{error}</Alert>}
                {message && <Alert variant="success">{message}</Alert>}

                <Form.Group>
                  <Form.Label className="mt-1">Name</Form.Label>
                  <Form.Control
                    type="text"
                    value={updatedDetails.name}
                    placeholder="Enter name"
                    minLength={10}
                    maxLength={100}
                    onChange={(e) =>
                      setUpdatedDetails({
                        ...updatedDetails,
                        name: e.target.value,
                      })
                    }
                  />
                </Form.Group>
                <Form.Group>
                  <Form.Label className="mt-1">Email</Form.Label>
                  <Form.Control
                    type="email"
                    value={updatedDetails.email}
                    placeholder="Enter Email"
                    onChange={(e) =>
                      setUpdatedDetails({
                        ...updatedDetails,
                        email: e.target.value,
                      })
                    }
                  />
                </Form.Group>
                <Form.Group>
                  <Form.Label className="mt-1">Portfolio</Form.Label>
                  <Form.Control
                    type="url"
                    value={updatedDetails.portfolio_url}
                    placeholder="Enter portfolio link"
                    minLength={16}
                    maxLength={100}
                    onChange={(e) =>
                      setUpdatedDetails({
                        ...updatedDetails,
                        portfolio_url: e.target.value,
                      })
                    }
                  />
                </Form.Group>
              </Modal.Body>
              <Modal.Footer>
                <Button
                  variant="secondary"
                  onClick={() => {
                    setShowDetailsModal(false);
                    setError("");
                    setMessage("");
                    setUpdatedDetails({});
                  }}
                >
                  Close
                </Button>
                <Button variant="dark" onClick={handleUpdateDetails}>
                  Update Details
                </Button>
              </Modal.Footer>
            </Modal>
          )}
          {selectedStudentDetails.resume_url && (
            <a
              href={selectedStudentDetails.resume_url}
              target="_blank"
              rel="noopener noreferrer"
            >
              <Button
                style={{
                  backgroundColor: "#282E3F",
                  color: "#fff",
                  border: "none",
                }}
                className="m-2"
              >
                <FaDownload /> Download Resume
              </Button>
            </a>
          )}
          <Button
            onClick={() => {
              setComments(
                selectedStudentDetails.comments || "No Previous Comments"
              );
              setShowCommentsModal(true);
            }}
            style={{
              backgroundColor: "#282E3F",
              color: "#fff",
              border: "none",
            }}
            className="ms-2"
          >
            Leave Comments on Resume
          </Button>
          {showCommentsModal && (
            <Modal
              show={showCommentsModal}
              onHide={() => {
                setShowCommentsModal(false);
              }}
              backdrop="static"
              keyboard={false}
              centered
            >
              <Modal.Header>
                <Modal.Title>Leave Comments on Resume</Modal.Title>
                <FaTimes
                  className="ms-auto"
                  style={{ cursor: "pointer" }}
                  onClick={() => {
                    setShowCommentsModal(false);
                  }}
                />
              </Modal.Header>
              <Modal.Body>
                <Form.Group>
                  <Form.Label className="mt-1">Previous Comments</Form.Label>
                  <Form.Control
                    as="textarea"
                    value={comments}
                    placeholder="Enter comments"
                    style={{
                      width: "100%",
                      marginTop: "5px",
                      padding: "10px",
                      borderRadius: "4px",
                      border: "1px solid #ccc",
                      color: "#333",
                      backgroundColor: "#EBECF2",
                    }}
                    onChange={(e) => setComments(e.target.value)}
                  />
                </Form.Group>
              </Modal.Body>
              <Modal.Footer>
                <Button
                  variant="secondary"
                  onClick={() => {
                    setShowCommentsModal(false);
                  }}
                >
                  Close
                </Button>
                <Button
                  variant="dark"
                  onClick={handleUpdateComments}
                  disabled={
                    comments === "No Previous Comments" ||
                    comments === selectedStudentDetails.comments
                  }
                >
                  Update Comments
                </Button>
              </Modal.Footer>
            </Modal>
          )}
          <Button
            onClick={() => {
              setShowPermissionsModal(true);
            }}
            style={{
              backgroundColor: "#282E3F",
              color: "#fff",
              border: "none",
            }}
            className="ms-2"
          >
            Manage Permissions
          </Button>
          {showPermissionsModal && (
            <Modal
              show={showPermissionsModal}
              onHide={() => {
                setShowPermissionsModal(false);
              }}
              backdrop="static"
              keyboard={false}
              centered
              fullscreen
            >
              <Modal.Header>
                <Modal.Title>Manage Student Permissions</Modal.Title>
                <FaTimes
                  className="ms-auto"
                  style={{ cursor: "pointer" }}
                  onClick={() => {
                    setShowPermissionsModal(false);
                  }}
                />
              </Modal.Header>
              <Modal.Body>
                <div className="container">
                  <div className="row">
                    {allPermissions.map((perm) => (
                      <div
                        key={perm._id}
                        className="col-12 col-md-6 col-lg-4 mb-3"
                      >
                        <label className="border rounded p-3 d-flex align-items-start h-100">
                          <input
                            type="checkbox"
                            className="form-check-input me-2 mt-1"
                            checked={modifiedPermissions.includes(perm.key)}
                            onChange={() => handleToggle(perm.key)}
                          />
                          <div>
                            <strong>{perm.name}</strong>
                            <div className="text-muted small">
                              {perm.description}
                            </div>
                          </div>
                        </label>
                      </div>
                    ))}
                  </div>
                </div>
              </Modal.Body>
              <Modal.Footer>
                <Button
                  variant="secondary"
                  onClick={() => {
                    setShowPermissionsModal(false);
                  }}
                >
                  Close
                </Button>
                <Button
                  variant="dark"
                  onClick={handleUpdatePermissions}
                  disabled={
                    JSON.stringify(modifiedPermissions.sort()) ===
                    JSON.stringify(selectedStudentDetails.permissions.sort())
                  }
                >
                  {updatingPermissions ? "Updating..." : "Update Permissions"}
                </Button>
              </Modal.Footer>
            </Modal>
          )}
          <hr />
        </div>
      )}
    </>
  );
}
