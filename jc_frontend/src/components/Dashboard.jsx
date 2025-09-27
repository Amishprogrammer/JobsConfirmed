import React, { useState } from "react";
import { Button, Nav } from "react-bootstrap";
import { useNavigate } from "react-router-dom";
import { FaHome, FaUser, FaBell, FaSignOutAlt, FaBars } from "react-icons/fa";

const BACKEND_API_URL = import.meta.env.VITE_BACKEND_URI;

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState("home");
  const [collapsed, setCollapsed] = useState(false);

  const navigate = useNavigate();
  const role = localStorage.getItem("role");
  const user = JSON.parse(localStorage.getItem(role));
  const token = localStorage.getItem("token");

  let rolePlural;

  if (role === "college") {
    rolePlural = "colleges";
  } else if (role === "student") {
    rolePlural = "students";
  }

  const handleLogout = async () => {
    try {
      const response = await fetch(
        `${BACKEND_API_URL}/api/${rolePlural}/logout`,
        {
          method: "POST",
          credentials: "include",
        }
      );
      if (response.ok) {
        const role = localStorage.getItem("role");
        localStorage.removeItem(role);
        localStorage.removeItem("role");
        localStorage.removeItem("token");
        localStorage.removeItem("college_id");
        navigate("/");
      } else {
        console.error("Logout failed");
      }
    } catch (err) {
      console.error("Error logging out:", err);
    }
  };

  const renderContent = () => {
    switch (activeTab) {
      case "home":
        return <div>Home Content</div>;
      case "profile":
        return <div>Profile Content</div>;
      case "alerts":
        return <div>Alerts Content</div>;
      case "other":
        return <div>Other Content</div>;
      default:
        return null;
    }
  };
  return (
    <div className="d-flex" style={{ minHeight: "100vh" }}>
      {/* Sidebar */}
      <div
        className={`bg-dark text-white d-flex flex-column align-items-start`}
        style={{
          width: collapsed ? "60px" : "20%",
          minWidth: collapsed ? "60px" : "200px",
          transition: "width 0.5s",
        }}
      >
        {/* Top: User name or collapse toggle */}
        <div className="w-100 d-flex align-items-center justify-content-between p-3 border-bottom">
          {!collapsed && <h5 className="mb-0">{user.name}</h5>}
          <FaBars
            className="cursor-pointer"
            onClick={() => setCollapsed(!collapsed)}
            size={20}
          />
        </div>

        {/* Nav links */}
        <Nav className="flex-column w-100 mt-3">

          <Nav.Link
            className={`text-white d-flex align-items-center ${
                activeTab === "alerts" ? "fw-bold" : ""
            }`}
            onClick={() => setActiveTab("alerts")}
          >
            <FaBell className="me-2" /> {!collapsed && "Alerts"}
          </Nav.Link>
            <Nav.Link
              className={`text-white d-flex align-items-center ${
                activeTab === "profile" ? "fw-bold" : ""
              }`}
              onClick={() => setActiveTab("profile")}
            >
              <FaUser className="me-2" /> {!collapsed && "Profile"}
            </Nav.Link>
  

          <Nav.Link
            className="text-danger mt-auto d-flex align-items-center"
            onClick={handleLogout}
          >
            <FaSignOutAlt className="me-2" /> {!collapsed && "Logout"}
          </Nav.Link>
        </Nav>
      </div>

      {/* Main content */}
      <div className="flex-grow-1 p-4">{renderContent()}</div>
    </div>
  );
}
