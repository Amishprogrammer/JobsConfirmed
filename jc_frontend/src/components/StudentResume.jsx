import React, { useEffect, useState } from "react";
import { FaDownload, FaUpload } from "react-icons/fa";

export default function StudentResume({
  token,
  BACKEND_API_URL,
  email,
  role,
}) {
  const [comments, setComments] = useState("No comments available.");
  const [selectedFile, setSelectedFile] = useState(null);
  const [studentData, setStudentData] = useState(null);
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    async function fetchStudentProfile() {
      try {
        const response = await fetch(`${BACKEND_API_URL}/api/students`, {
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
      } catch (error) {
        console.error("Error fetching student profile:", error);
      }
    }
    fetchStudentProfile();
  }, [BACKEND_API_URL, token, selectedFile, email, role]);

  const handleFileChange = (e) => {
      const selectedFile = e.target.files[0];
      if (!selectedFile) return;
      
      const allowedTypes = ["application/pdf", 
        "application/msword", 
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"];
        
        if (!allowedTypes.includes(selectedFile.type)) {
            setError("Invalid file type. Only PDF, DOC, and DOCX are allowed.");
            return;
        }
        setError("");
        setSelectedFile(selectedFile);
  };

  const handleUpload = async () => {
    if (error) return;
    if (!selectedFile) return;
    setUploading(true);
    const formData = new FormData();
    formData.append("file", selectedFile);
    let res = await fetch(`${BACKEND_API_URL}/api/files/upload-file`, {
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
    setComments("No comments available.");
    const updatedDetails = {
      resume_url: data.url,
      comments: comments,
    };
    res = await fetch(`${BACKEND_API_URL}/api/students/${studentData._id}`, {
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
    setUploading(false);
    setSelectedFile(null);
    alert("Resume uploaded successfully");
    console.log("File uploaded and student profile updated successfully");
  };

  return (
    <>
      <div
        className="w-100 border rounded shadow-sm p-2 text-white mb-2"
        style={{ backgroundColor: "#282E3F" }}
      >
        <h4 className="mb-0" style={{ textAlign: "center" }}>
          Manage Your Resume
        </h4>
      </div>

    <div className="container-fluid mt-4 border p-3 rounded" style={{ backgroundColor: "#F8F9FA" }}>
      {studentData?.resume_url ? (
        <div>
            <div className="mb-3">
          <a href={studentData.resume_url} target="_blank" rel="noopener noreferrer" download>
            <button className="btn" style={{ backgroundColor: "#282E3F", color: "#fff" }}><FaDownload /> Download Resume</button>
          </a>
          </div>
          <button onClick={handleUpload} disabled={!selectedFile || uploading} className="btn me-3" style={{ backgroundColor: "#282E3F", color: "#fff" }}>
            <FaUpload /> Update Resume
          </button>
          <input type="file" onChange={handleFileChange} />
          {error && <p style={{ color: "red" }}>{error}</p>}
        </div>
      ) : (
        <div>
          <button onClick={handleUpload} disabled={!selectedFile || uploading} className="btn me-3" style={{ backgroundColor: "#282E3F", color: "#fff" }}>
            <FaUpload /> Upload Resume
          </button>
          <input type="file" onChange={handleFileChange} />
          {error && <p style={{ color: "red" }}>{error}</p>}
        </div>
      )}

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
