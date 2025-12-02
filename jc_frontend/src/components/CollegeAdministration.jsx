import { useState } from "react";
import { lazy } from "react";
const StudentManagement = lazy(() => import("./StudentManagement"));
const ManageTeam = lazy(() => import("./ManageTeam"));
const AnalyticsDashboard = lazy(() => import("./AnalyticsDashboard"));


export default function CollegeAdministration({
  token,
  BACKEND_API_URL,
  email,
  role,
  college_id,
  user_permissions,
}) {
  const [activeSection, setActiveSection] = useState(null);

  // Map section names to components
  const sections = {
    StudentManagement,
    AnalyticsDashboard,
    ManageTeam,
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
        user_permissions={user_permissions}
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
