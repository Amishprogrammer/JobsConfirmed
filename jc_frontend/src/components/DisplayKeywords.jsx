import { useEffect, useState } from "react";
import { formatDateTime } from "../utils/DateTimeFormatter";
import { formatKeyword } from "../utils/KeywordFormatter";
import { Spinner } from "react-bootstrap";

export default function DisplayKeywords({
  token,
  college_id,
  onKeywordClick,
  BACKEND_API_URL,
  reloadKeywords,
  email,
  role,
}) {
  const [keywords, setKeywords] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchKeywords = async () => {
      try {
        const response = await fetch(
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
        setKeywords(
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
    };

    if (college_id) fetchKeywords();
  }, [college_id, reloadKeywords]);

  if (loading)
    return (
      <div className="text-center">
        <Spinner animation="border" />
      </div>
    );

  // Utility function (can be defined outside your component)

  return (
    <div className="d-flex flex-wrap gap-3 pt-3">
      <div className="w-100 border rounded shadow-sm p-2" style={{ backgroundColor: "#282E3F", color: "white" }}>
        <h4 className="mb-0" style={{ textAlign: "center" }}>
          {role === "student" ? "Subscribed" : "Active"} Keywords
        </h4>
      </div>
      {keywords.length > 0 ? (
        keywords.map((k) => (
          <div
            key={k._id}
            className="p-3 border rounded shadow-sm cursor-pointer"
            style={{ width: "100%", backgroundColor: "#EBECF2" }}
            onClick={() => onKeywordClick(k._id, k.keyword)}
          >
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                height: "100%",
              }}
            >
              <h5 className="mb-2">{formatKeyword(k.keyword)}</h5>

              <div
                style={{
                  marginTop: "auto",
                  textAlign: "right",
                  fontSize: "0.85em",
                  color: "#6c757d",
                }}
              >
                <p className="mb-1">
                  <strong>Created:</strong> {formatDateTime(k.createdAt)}
                </p>
                <p className="mb-0">
                  <strong>Updated:</strong> {formatDateTime(k.updatedAt)}
                </p>
              </div>
            </div>
          </div>
        ))
      ) : (
        <div className="d-flex flex-wrap w-100 justify-content-center">No keywords found</div>
      )}
    </div>
  );
}
