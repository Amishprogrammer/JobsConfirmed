import { useState, useEffect } from "react";
import { Badge, Button, Form, Spinner } from "react-bootstrap";
import { FaArrowLeft } from "react-icons/fa";

export default function StudentManagement({ onBack, token, BACKEND_API_URL, email, role }) {
  const [students, setStudents] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [loadingStudents, setLoadingStudents] = useState(false);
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

  const fetchStudents = async (term) => {
    try {
      setLoadingStudents(true);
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
      <div className="d-flex justify-content-center">
      {loadingStudents && (
        <Spinner animation="border" className="d-flex justify-content-center" />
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
            <div className="d-flex justify-content-between align-items-center">
              <div>
                <h6 className="mb-0">{student.name}</h6>
                <small className="text-muted">{student.email}</small>
                <Badge bg={student.isBlocked ? "danger" : "success"} className="ms-2">
                  {student.isBlocked ? "Blocked" : "Active"}
                </Badge>
              </div>
            </div>
          </div>
        );
      })}
    </>
  );
}
