import React, { useEffect, useState } from "react";
import { Badge, Button, Spinner } from "react-bootstrap";
import { formatKeyword } from "../utils/KeywordFormatter";
import { FaPlus, FaTimes, FaArrowLeft } from "react-icons/fa";
import { apiFetch } from "../utils/APIFetcher";

export default function KeywordSubscription({
  onBack,
  token,
  BACKEND_API_URL,
  email,
  role,
  college_id,
}) {
  const [collegeKeywords, setCollegeKeywords] = useState([]);
  const [studentKeywords, setStudentKeywords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [reloadFlag, setReloadFlag] = useState(false);

  // Fetch keywords from APIs
  useEffect(() => {
    async function fetchCollegeKeywords() {
      try {
        const response = await apiFetch(
          `${BACKEND_API_URL}/api/keywords/${college_id}/unsubscribed`,
          {
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email: email, role: role }),
            },
          }
        );
        const data = await response.json();

        setCollegeKeywords(
          (data.keywords || []).sort((a, b) => {
            const keywordA = a.keyword.toLowerCase();
            const keywordB = b.keyword.toLowerCase();

            if (keywordA < keywordB) {
              return -1;
            }
            if (keywordA > keywordB) {
              return 1;
            }
            return 0;
          })
        );
      } catch (err) {
        console.error("Error fetching keywords:", err);
      } finally {
        setLoading(false);
      }
    }
    fetchCollegeKeywords();
  }, [reloadFlag]);

  useEffect(() => {
    async function fetchStudentKeywords() {
      try {
        const response = await apiFetch(
          `${BACKEND_API_URL}/api/keywords/${college_id}/subscribed`,
          {
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email: email, role: role }),
            },
          }
        );
        const data = await response.json();

        setStudentKeywords(
          (data.keywords || []).sort((a, b) => {
            const keywordA = a.keyword.toLowerCase();
            const keywordB = b.keyword.toLowerCase();

            if (keywordA < keywordB) {
              return -1;
            }
            if (keywordA > keywordB) {
              return 1;
            }
            return 0;
          })
        );
      } catch (err) {
        console.error("Error fetching keywords:", err);
      } finally {
        setLoading(false);
      }
    }
    fetchStudentKeywords();
  }, [reloadFlag]);

  // Move from college -> student
  const handleSubscribe = (keyword) => {
    setCollegeKeywords(collegeKeywords.filter((k) => k._id !== keyword._id));
    setStudentKeywords([...studentKeywords, keyword]);
  };

  // Move from student -> college
  const handleUnsubscribe = (keyword) => {
    setStudentKeywords(studentKeywords.filter((k) => k._id !== keyword._id));
    setCollegeKeywords([...collegeKeywords, keyword]);
  };

  // Submit student keywords to backend
  const handleSubmit = async () => {
    setSaving(true);
    try {
      const res = await apiFetch(
        `${BACKEND_API_URL}/api/students/save-subscribed-keywords`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
          body: JSON.stringify({
            keywords: studentKeywords.map((k) => k._id),
          }),
        }
      );
      if (!res.ok) throw new Error("Failed to save preferences");
      setReloadFlag(!reloadFlag);
    } catch (err) {
      console.error(err);
      alert("Error saving preferences");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <Spinner animation="border" />;

  return (
    <div className="container-fluid mt-4">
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
          Manage Your Keyword Subscriptions
        </h4>
      </div>
      <div className="row mt-3">
        {/* College Keywords */}
        <div className="col-md-12 border border-dark p-3 shadow-sm m-2 rounded">
          <h5>Available Keywords</h5>
          <div className="d-flex flex-wrap gap-2">
            {collegeKeywords.map((keyword) => (
              <Badge key={keyword._id} bg="secondary" className="p-0">
                {keyword.name}{" "}
                <Button
                  size="sm"
                  onClick={() => handleSubscribe(keyword)}
                  className="btn-info"
                  style={{ fontSize: "0.75rem" }}
                >
                  {formatKeyword(keyword.keyword)} <FaPlus />
                </Button>
              </Badge>
            ))}
            {collegeKeywords.length === 0 && <p>No available keywords</p>}
          </div>
        </div>

        {/* Student Keywords */}
        <div className="col-md-12 border border-dark p-3 shadow-sm m-2 rounded">
          <h5>Subscribed Keywords</h5>
          <div className="d-flex flex-wrap gap-2">
            {studentKeywords.map((keyword) => (
              <Badge key={keyword._id} bg="info" className="p-0">
                {keyword.name}{" "}
                <Button
                  size="sm"
                  onClick={() => handleUnsubscribe(keyword)}
                  className="btn-success"
                  style={{ fontSize: "0.75rem" }}
                >
                  {formatKeyword(keyword.keyword)} <FaTimes />
                </Button>
              </Badge>
            ))}
            {studentKeywords.length === 0 && <p>No keywords subscribed</p>}
          </div>
        </div>
      </div>

      {/* Submit button */}
      <div className="mt-3 mb-4">
        <Button
          onClick={handleSubmit}
          disabled={saving}
          className="btn"
          style={{ backgroundColor: "#282E3F", border: "none" }}
        >
          {saving ? "Saving..." : "Save Preferences"}
        </Button>
      </div>
    </div>
  );
}
