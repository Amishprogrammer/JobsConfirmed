import React, { useEffect, useMemo, useState } from "react";
import DOMPurify from "dompurify";
import TextEditor from "./TextEditor";
import "../assets/css/editor-style.css";
import { apiFetch } from "../utils/APIFetcher";

export default function HomeEditor({ token, BACKEND_API_URL, email, role, college_id }) {
  const [content, setContent] = useState("");
  const [initialData, setInitialData] = useState("");
  const [editing, setEditing] = useState(false);
  const [loading, setLoading] = useState(true);

  // Fetch content initially
  useEffect(() => {
    const fetchContent = async () => {
      try {
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/colleges/${college_id}/get-home-content`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email: email, role: role }),
            },
          }
        );
        const data = await res.json();
        setInitialData(data.content || "");
        setContent(data.content || "");
      } catch (err) {
        console.error("Error fetching content:", err);
      } finally {
        setLoading(false);
      }
    };

    fetchContent();
  }, [BACKEND_API_URL, token, role]);

  // Save updated content
  const handleSave = async () => {
    try {
      const res = await apiFetch(
        `${BACKEND_API_URL}/api/colleges/${college_id}/save-home-content`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
          body: JSON.stringify({ content }),
        }
      );

      if (!res.ok) throw new Error("Failed to save content");

      setEditing(false);
      setInitialData(content);
    } catch (err) {
      console.error(err);
      alert("Failed to save content");
    }
  };

  // Sanitize server-fetched HTML before rendering (defense-in-depth against stored XSS).
  // DOMPurify's default config preserves normal rich-text formatting tags.
  const sanitizedContent = useMemo(() => DOMPurify.sanitize(content), [content]);

  if (loading) return <div>Loading...</div>;

  return (
    <div className="container-fluid mt-2">
      <div className="mb-2">
        {role === "college" && !editing && (
          <button className="btn text-white" onClick={() => setEditing(true)} style={{ backgroundColor: '#282E3F', border: 'none' }}>
            Edit
          </button>
        )}
        {editing && role === "college" && (
          <>
            <button className="btn btn-success me-2" onClick={handleSave}>
              Save
            </button>
            <button
              className="btn btn-secondary"
              onClick={() => {
                setEditing(false);
                setContent(initialData);
              }}
            >
              Cancel
            </button>
          </>
        )}
      </div>

      {editing && (
        <TextEditor
          onChange={setContent}
          token={token}
          BACKEND_API_URL={BACKEND_API_URL}
          email={email}
          role={role}
          initialData={content}
        />
      )}

      <div className="p-3 rounded mt-3 editor-content" style={{ backgroundColor: "#EBECF2" }}>
        <div dangerouslySetInnerHTML={{ __html: sanitizedContent }} />
      </div>
    </div>
  );
}
