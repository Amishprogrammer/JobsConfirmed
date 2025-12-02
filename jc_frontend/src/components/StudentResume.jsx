import React, { useEffect, useState } from "react";
import { FaDownload, FaUpload, FaArrowLeft } from "react-icons/fa";
import { Button, Modal } from "react-bootstrap";
import { apiFetch } from "../utils/APIFetcher";

export default function StudentResume({
  onBack,
  token,
  BACKEND_API_URL,
  email,
  role,
  college_id,
}) {
  const [comments, setComments] = useState("No comments available.");
  const [selectedFile, setSelectedFile] = useState(null);
  const [studentData, setStudentData] = useState(null);
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);
  const [showModal, setShowModal] = useState(false);

  useEffect(() => {
    async function fetchStudentProfile() {
      try {
        const response = await apiFetch(`${BACKEND_API_URL}/api/students`, {
          method: "GET",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
            Key: JSON.stringify({ email: email, role: role }),
          },
        });
        if (!response.ok) {
          throw new Error("Failed to fetch student profile");
        }
        const data = await response.json();
        setStudentData(data.student);
        setComments(data.student.comments || "No comments available.");
      } catch (error) {
        console.error("Error fetching student profile:", error);
      }
    }
    fetchStudentProfile();
  }, [BACKEND_API_URL, token, selectedFile, email, role]);

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (!selectedFile) return;

    const allowedTypes = [
      "application/pdf",
      "application/msword",
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ];

    if (!allowedTypes.includes(selectedFile.type)) {
      setError("Invalid file type. Only PDF, DOC, and DOCX are allowed.");
      return;
    }
    setError("");
    setSelectedFile(selectedFile);
  };

  const handleUploadClick = () => {
    setShowModal(true);
  };

  const handleUpload = async () => {
    if (error) return;
    if (!selectedFile) return;
    setUploading(true);
    const formData = new FormData();
    formData.append("file", selectedFile);
    let res = await apiFetch(`${BACKEND_API_URL}/api/files/upload-file`, {
      headers: {
        Authorization: `Bearer ${token}`,
        Key: JSON.stringify({ email: email, role: role }),
      },
      method: "POST",
      body: formData,
    });
    if (!res.ok) {
      console.error("File upload failed");
      return;
    }
    const data = await res.json();
    const updatedDetails = {
      resume_url: data.url,
    };
    res = await apiFetch(`${BACKEND_API_URL}/api/students/${studentData._id}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
        Key: JSON.stringify({ email: email, role: role }),
      },
      body: JSON.stringify(updatedDetails),
    });
    if (!res.ok) {
      console.error("Failed to update student profile with resume URL");
    }
    alert("Resume uploaded successfully");
    setTimeout(() => {
      setShowModal(false);
      setSelectedFile(null);
      setUploading(false);
    }, 1000);
    console.log("File uploaded and student profile updated successfully");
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
        <h4 className="mb-0" style={{ textAlign: "center" }}>
          Manage Your Resume
        </h4>
      </div>

      <div
        className="container-fluid mt-4 border p-3 rounded"
        style={{ backgroundColor: "#F8F9FA" }}
      >
        {studentData?.resume_url ? (
          <div className="d-flex align-items-center gap-2 mb-3">
            <a
              href={studentData.resume_url}
              target="_blank"
              rel="noopener noreferrer"
            >
              <Button
                style={{
                  backgroundColor: "#282E3F",
                  color: "#fff",
                  border: "none",
                }}
              >
                <FaDownload /> Download Resume
              </Button>
            </a>

            <Button
              style={{
                backgroundColor: "#282E3F",
                color: "#fff",
                border: "none",
              }}
              onClick={handleUploadClick}
            >
              <FaUpload /> Update Resume
            </Button>
          </div>
        ) : (
          <div className="mb-3">
            <Button
              style={{
                backgroundColor: "#282E3F",
                color: "#fff",
                border: "none",
              }}
              onClick={handleUploadClick}
            >
              <FaUpload /> Upload Resume
            </Button>
          </div>
        )}

        {/* Modal */}
        <Modal
          show={showModal}
          onHide={() => setShowModal(false)}
          backdrop="static"
          centered
        >
          <Modal.Header closeButton>
            <Modal.Title>
              {studentData?.resume_url ? "Update Resume" : "Upload Resume"}
            </Modal.Title>
          </Modal.Header>
          <Modal.Body>
            <input type="file" onChange={handleFileChange} />
            {error && <p style={{ color: "red" }}>{error}</p>}
          </Modal.Body>
          <Modal.Footer>
            <Button variant="secondary" onClick={() => setShowModal(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleUpload}
              disabled={!selectedFile || uploading}
              style={{
                backgroundColor: "#282E3F",
                color: "#fff",
                border: "none",
              }}
            >
              {uploading ? "Uploading..." : "Submit"}
            </Button>
          </Modal.Footer>
        </Modal>

        <div style={{ marginTop: "20px" }}>
          <label htmlFor="comments">
            <strong>College Comments:</strong>
          </label>
          <textarea
            id="comments"
            value={comments}
            readOnly
            rows={5}
            style={{
              width: "100%",
              marginTop: "5px",
              padding: "10px",
              borderRadius: "4px",
              border: "1px solid #ccc",
              color: "#333",
              backgroundColor: "#EBECF2",
            }}
          />
        </div>
      </div>
    </>
  );
}
