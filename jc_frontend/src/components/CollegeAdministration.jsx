import { useState, lazy } from "react";
import {
  FaUserGraduate,
  FaChartLine,
  FaUsers,
  FaCodeBranch,
  FaChartPie,
} from "react-icons/fa";

const StudentManagement = lazy(() => import("./StudentManagement"));
const ManageTeam = lazy(() => import("./ManageTeam"));
const AnalyticsDashboard = lazy(() => import("./AnalyticsDashboard"));
const TeamAnalytics = lazy(() => import("./TeamAnalytics"));
const BranchManager = lazy(() => import("./BranchManager"));

export default function CollegeAdministration({
  token,
  BACKEND_API_URL,
  email,
  role,
  college_id,
  user_permissions,
}) {
  const [activeSection, setActiveSection] = useState(null);

  const sections = [
    {
      key: "StudentManagement",
      label: "Students",
      icon: FaUserGraduate,
      Component: StudentManagement,
      description: "Manage student profiles, verifications and placement status.",
    },
    {
      key: "BranchManager",
      label: "Branches",
      icon: FaCodeBranch,
      Component: BranchManager,
      description: "Add, edit, and organize academic branches.",
    },
    {
      key: "TeamAnalytics",
      label: "Team Analytics",
      icon: FaChartPie,
      Component: TeamAnalytics,
      description: "Cross-branch dashboards: engagement, funnel, comparisons.",
    },
    {
      key: "AnalyticsDashboard",
      label: "Keyword Analytics",
      icon: FaChartLine,
      Component: AnalyticsDashboard,
      description: "Login activity and keyword click breakdown.",
    },
    {
      key: "ManageTeam",
      label: "Manage Team",
      icon: FaUsers,
      Component: ManageTeam,
      description: "Invite teammates, scope access to branches.",
    },
  ];

  const Active = sections.find((s) => s.key === activeSection);
  if (Active) {
    const C = Active.Component;
    return (
      <C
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

  return (
    <>
      <div
        className="w-100 border rounded shadow-sm p-2 text-white mb-3"
        style={{ backgroundColor: "#282E3F" }}
      >
        <h4 className="mb-0 text-center">Administration</h4>
      </div>
      <div className="row g-3">
        {sections.map((section) => {
          const IconComp = section.icon;
          return (
            <div key={section.key} className="col-12 col-md-6 col-lg-4">
              <div
                className="border-0 shadow-sm rounded p-3 h-100 d-flex flex-column"
                style={{
                  cursor: "pointer",
                  backgroundColor: "#fff",
                  transition: "transform 0.15s, box-shadow 0.15s",
                }}
                onClick={() => setActiveSection(section.key)}
                onMouseEnter={(e) => {
                  e.currentTarget.style.transform = "translateY(-2px)";
                  e.currentTarget.style.boxShadow = "0 8px 24px rgba(0,0,0,0.08)";
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.transform = "translateY(0)";
                  e.currentTarget.style.boxShadow = "0 4px 12px rgba(0,0,0,0.04)";
                }}
              >
                <div
                  className="d-flex align-items-center justify-content-center mb-3"
                  style={{
                    width: 48,
                    height: 48,
                    borderRadius: 12,
                    backgroundColor: "#282E3F",
                    color: "#DEDA6A",
                    fontSize: 22,
                  }}
                >
                  <IconComp />
                </div>
                <div className="fw-bold mb-1">{section.label}</div>
                <div className="text-muted small">{section.description}</div>
              </div>
            </div>
          );
        })}
      </div>
    </>
  );
}
