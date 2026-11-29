import { useState, useEffect, useCallback, useRef } from "react";
import { Form, Spinner } from "react-bootstrap";
import { lazy } from "react";

const StudentResume = lazy(() => import("./StudentResume"));
const KeywordSubscription = lazy(() => import("./KeywordSubscription"));
// LinkedInCredentials removed from this menu (2026-09-20): that form
// collected a student's LinkedIn username/password for central storage,
// which nothing in the automation pipeline ever actually read back out.
// Superseded by a locally-captured LinkedIn session on the student's own
// machine -- see LinkedInCredentials.jsx's own header comment.

export default function StudentAdministration({
  token,
  BACKEND_API_URL,
  email,
  role,
  college_id,
}) {
  const [activeSection, setActiveSection] = useState(null);
    const sections = {
    KeywordSubscription,
    StudentResume,
  };
  if (activeSection) {
    const ActiveComponent = sections[activeSection];
    return (
      <ActiveComponent
        onBack={() => setActiveSection(null)}
        token={token}
        BACKEND_API_URL={BACKEND_API_URL}
        email={email}
        role={role}
        college_id={college_id}
      />
    );
  }

  // Default menu view
  return (
        <>
     <div
      className="w-100 border rounded shadow-sm p-2 text-white mb-3"
      style={{ backgroundColor: "#282E3F" }}
    >
      <h4 className="mb-0" style={{ textAlign: "center" }}>
        Administration Menu
      </h4>
    </div>
    <div className="d-flex flex-wrap gap-3">
      {Object.keys(sections).map((key) => (
        <div
          key={key}
          className="fw-bold text-white p-3 rounded"
          style={{
            textAlign: "center",
            cursor: "pointer",
            minWidth: "200px",
            backgroundColor: "#282E3F",
          }}
          onClick={() => setActiveSection(key)}
        >
          {key.replace(/([A-Z])/g, " $1").trim()}
        </div>
      ))}
    </div>
    </>
  );
}
