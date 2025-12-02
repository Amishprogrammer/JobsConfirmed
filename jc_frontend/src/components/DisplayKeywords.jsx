import { useEffect, useState } from "react";
import { formatDateTime } from "../utils/DateTimeFormatter";
import { formatKeyword } from "../utils/KeywordFormatter";
import { Spinner } from "react-bootstrap";
import { FaTrash } from "react-icons/fa";
import { lazy } from "react";
import { apiFetch } from "../utils/APIFetcher";

const NoPermission = lazy(() => import("./NoPermission"));

export default function DisplayKeywords({
  token,
  college_id,
  onKeywordClick,
  BACKEND_API_URL,
  reloadKeywords,
  email,
  role,
  user_permissions,
  no_permission_callback,
}) {
  const [keywords, setKeywords] = useState([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    const fetchKeywords = async () => {
      try {
        if (!user_permissions.includes("view_keywords")) {
          return;
        }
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


  const handleDeleteKeyword = async (keywordId) => {
    try {
      const response = await apiFetch(
        `${BACKEND_API_URL}/api/keywords/${college_id}/subscribed/${keywordId}`,
        {
          method: "DELETE",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
        }
      );
      if (response.ok) {
        setKeywords((prevKeywords) =>
          prevKeywords.filter((k) => k._id !== keywordId)
        );
      } else {
        console.error("Error deleting keyword:", response.statusText);
      }
    } catch (err) {
      console.error("Error deleting keyword:", err);
    }
  };

  if (!user_permissions.includes("view_keywords")) {
    return <NoPermission action={no_permission_callback} params={""} />;
  }
  return (
    <div className="d-flex flex-wrap gap-3 pt-3">
      <div
        className="w-100 border rounded shadow-sm p-2"
        style={{ backgroundColor: "#282E3F", color: "white" }}
      >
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
                {user_permissions.includes("delete_keywords") && (
                  <button
                    className="btn btn-danger btn-sm"
                    onClick={(e) => {
                      e.stopPropagation();
                      if (
                        window.confirm(
                          "Are you sure you want to delete this keyword?"
                      )
                    ) {
                      handleDeleteKeyword(k._id);
                    }
                  }}
                  title="Delete keyword"
                  style={{
                    background: "none",
                    color: "#E03326",
                    fontSize: "1.2em",
                    border: "none",
                  }}
                >
                  <FaTrash />
                </button>
              )}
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
        <div className="d-flex flex-wrap w-100 justify-content-center">
          No keywords found
        </div>
      )}
    </div>
  );
}
