import { useState } from "react";
import { lazy } from "react";
import { Modal, Button, Nav } from "react-bootstrap";
import { useNavigate } from "react-router-dom";
import { usePushNotifications } from "../utils/usePushNotifications";
import {
  FaUser,
  FaBell,
  FaSignOutAlt,
  FaBars,
  FaEye,
  FaBookmark,
  FaHourglassHalf,
  FaUsers,
  FaTimes,
  FaUserCircle,
  FaKey,
} from "react-icons/fa";
const AddAlerts = lazy(() => import("./AddAlerts"));
const DisplayKeywords = lazy(() => import("./DisplayKeywords"));
const DisplayAlerts = lazy(() => import("./DisplayAlerts"));
const ViewedJobs = lazy(() => import("./ViewedJobs"));
const Bookmarks = lazy(() => import("./Bookmarks"));
const VerifyStudentRegistration = lazy(() =>
  import("./VerifyStudentRegistration")
);
const Referrals = lazy(() => import("./Referrals"));
const StudentAdministration = lazy(() => import("./StudentAdministration"));
const CollegeAdministration = lazy(() => import("./CollegeAdministration"));
const HomeEditor = lazy(() => import("./HomeEditor"));

const BACKEND_API_URL = import.meta.env.VITE_BACKEND_URI;
const vapidPublicKey = import.meta.env.VITE_VAPID_PUBLIC_KEY;

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState("");
  const [collapsed, setCollapsed] = useState(true);
  const [showConfirm, setShowConfirm] = useState(false);
  const [keywordId, setKeywordId] = useState("");
  const [keyword, setKeyword] = useState(null);
  const [reloadKeywords, setReloadKeywords] = useState(0);
  const [showAccountSettings, setShowAccountSettings] = useState(false);

  const navigate = useNavigate();
  const role = localStorage.getItem("role");
  const user = JSON.parse(localStorage.getItem("user"));
  const token = localStorage.getItem("token");
  const college_id = localStorage.getItem("college_id");
  const user_permissions = JSON.parse(
    localStorage.getItem("user_permissions") || "[]"
  );
  const { isSubscribed } = usePushNotifications({
    vapidPublicKey: vapidPublicKey,
    backendUrl: BACKEND_API_URL,
    token: token,
    email: user.email,
    role: role,
  });

  let rolePlural;

  if (role === "college") {
    rolePlural = "colleges";
  } else if (role === "student") {
    rolePlural = "students";
  }

  const handleLogout = async () => {
    try {
      const response = await fetch(`${BACKEND_API_URL}/api/auth/logout`, {
        method: "POST",
        credentials: "include",
      });
      if (response.ok) {
        localStorage.removeItem("user");
        localStorage.removeItem("role");
        localStorage.removeItem("token");
        localStorage.removeItem("college_id");
        localStorage.removeItem("user_permissions");
        navigate("/");
      } else {
        console.error("Logout failed");
      }
    } catch (err) {
      console.error("Error logging out:", err);
    }
  };

  const confirmLogout = () => {
    setShowConfirm(false);
    handleLogout();
  };

  const onKeywordClick = (keyword_id, keyword) => {
    setKeywordId(keyword_id);
    setKeyword(keyword);
  };

  const onBackClick = () => {
    setKeyword(null);
    setKeywordId("");
  };

  const handleChangePassword = () => {
    alert("Password change functionality to be implemented.");
  };

  const renderContent = () => {
    switch (activeTab) {
      case "alerts":
        return (
          <div>
            {keyword ? (
              <DisplayAlerts
                token={token}
                keywordId={keywordId}
                keyword={keyword}
                onBackClick={onBackClick}
                BACKEND_API_URL={BACKEND_API_URL}
                email={user.email}
                role={role}
                user_permissions={user_permissions}
              />
            ) : (
              <>
                {user_permissions.includes("add_keywords") && (
                  <AddAlerts
                    role={role}
                    token={token}
                    college_id={college_id}
                    BACKEND_API_URL={BACKEND_API_URL}
                    setReloadKeywords={setReloadKeywords}
                    email={user.email}
                    user_permissions={user_permissions}
                  />
                )}
                <DisplayKeywords
                  token={token}
                  college_id={college_id}
                  onKeywordClick={onKeywordClick}
                  BACKEND_API_URL={BACKEND_API_URL}
                  reloadKeywords={reloadKeywords}
                  email={user.email}
                  role={role}
                  user_permissions={user_permissions}
                  no_permission_callback={setActiveTab}
                />
              </>
            )}
          </div>
        );
      case "referrals":
        return (
          <Referrals
            token={token}
            BACKEND_API_URL={BACKEND_API_URL}
            email={user.email}
            role={role}
            user_permissions={user_permissions}
            no_permission_callback={setActiveTab}
          />
        );
      case "viewedJobs":
        return (
          <ViewedJobs
            token={token}
            BACKEND_API_URL={BACKEND_API_URL}
            email={user.email}
            role={role}
            user_permissions={user_permissions}
            no_permission_callback={setActiveTab}
          />
        );
      case "bookmarks":
        return (
          <Bookmarks
            token={token}
            BACKEND_API_URL={BACKEND_API_URL}
            email={user.email}
            role={role}
            user_permissions={user_permissions}
            no_permission_callback={setActiveTab}
          />
        );
      case "administration":
        return role === "student" ? (
          <StudentAdministration
            token={token}
            BACKEND_API_URL={BACKEND_API_URL}
            email={user.email}
            role={role}
            college_id={college_id}
          />
        ) : (
          <CollegeAdministration
            token={token}
            BACKEND_API_URL={BACKEND_API_URL}
            email={user.email}
            role={role}
            college_id={college_id}
            user_permissions={user_permissions}
          />
        );
      case "pendingVerification":
        return (
          <VerifyStudentRegistration
            token={token}
            BACKEND_API_URL={BACKEND_API_URL}
            email={user.email}
            role={role}
            college_id={college_id}
            user_permissions={user_permissions}
            no_permission_callback={setActiveTab}
          />
        );
      default:
        return (
          <HomeEditor
            token={token}
            BACKEND_API_URL={BACKEND_API_URL}
            email={user.email}
            role={role}
            college_id={college_id}
          />
        );
    }
  };
  return (
    <div className="d-flex" style={{ minHeight: "100vh" }}>
      {/* Sidebar */}
      <div
        className={`text-white d-flex flex-column align-items-start`}
        style={{
          position: "fixed",
          minHeight: "100vh",
          height: "100%",
          width: collapsed ? "60px" : "100%",
          minWidth: collapsed ? "60px" : "100%",
          backgroundColor: "#282E3F",
          transition: "width 0.5s",
          zIndex: 1000,
        }}
      >
        {/* Top: User name or collapse toggle */}
        <div className="w-100 d-flex align-items-center justify-content-between p-3 border-bottom">
          {!collapsed && <h5 className="mb-0">{user.name}</h5>}
          {collapsed && (
            <FaBars
              className="cursor-pointer"
              onClick={() => setCollapsed(!collapsed)}
              size={20}
            />
          )}
          {!collapsed && (
            <FaTimes
              className="cursor-pointer"
              onClick={() => setCollapsed(!collapsed)}
              size={20}
            />
          )}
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
              activeTab === "referrals" ? "fw-bold" : ""
            }`}
            onClick={() => setActiveTab("referrals")}
          >
            <FaUsers className="me-2" /> {!collapsed && "Referrals"}
          </Nav.Link>
          <Nav.Link
            className={`text-white d-flex align-items-center ${
              activeTab === "viewedJobs" ? "fw-bold" : ""
            }`}
            onClick={() => setActiveTab("viewedJobs")}
          >
            <FaEye className="me-2" /> {!collapsed && "Viewed Jobs"}
          </Nav.Link>
          <Nav.Link
            className={`text-white d-flex align-items-center ${
              activeTab === "bookmarks" ? "fw-bold" : ""
            }`}
            onClick={() => setActiveTab("bookmarks")}
          >
            <FaBookmark className="me-2" /> {!collapsed && "Bookmarks"}
          </Nav.Link>
          {role === "college" && (
            <Nav.Link
              className={`text-white d-flex align-items-center ${
                activeTab === "pendingVerification" ? "fw-bold" : ""
              }`}
              onClick={() => setActiveTab("pendingVerification")}
            >
              <FaHourglassHalf className="me-2" />{" "}
              {!collapsed && "Verification Requests"}
            </Nav.Link>
          )}
          <Nav.Link
            className={`text-white d-flex align-items-center ${
              activeTab === "administration" ? "fw-bold" : ""
            }`}
            onClick={() => setActiveTab("administration")}
          >
            <FaUser className="me-2" /> {!collapsed && "Administration"}
          </Nav.Link>

          <Nav.Link
            className="text-white mt-auto d-flex align-items-center"
            onClick={() => setShowAccountSettings(true)} // open confirm modal
          >
            <FaUserCircle className="me-2" /> {!collapsed && "Account Settings"}
          </Nav.Link>

          <Modal
            show={showAccountSettings}
            onHide={() => setShowAccountSettings(false)}
            centered
            backdrop="static"
          >
            <Modal.Header>
              <Modal.Title>Manage Your Account</Modal.Title>
              <FaTimes
                className="ms-auto"
                style={{ cursor: "pointer" }}
                onClick={() => {
                  setShowAccountSettings(false);
                }}
              />
            </Modal.Header>
            <Modal.Body>
              <div className="d-flex align-items-center mb-3">
              <button
                className="text-white p-2 rounded me-3"
                style={{
                  textAlign: "center",
                  cursor: "pointer",
                  backgroundColor: "#282E3F",
                }}
                onClick={() => {handleChangePassword();}}
              >
                <FaKey className="me-2" /> Change Password
              </button>
              </div>
            </Modal.Body>
            <Modal.Footer>
              <Button
                variant="secondary"
                onClick={() => {
                  setShowAccountSettings(false);
                }}
              >
                Close
              </Button>
            </Modal.Footer>
          </Modal>

          <Nav.Link
            className="text-danger mt-auto d-flex align-items-center"
            onClick={() => setShowConfirm(true)} // open confirm modal
          >
            <FaSignOutAlt className="me-2" /> {!collapsed && "Logout"}
          </Nav.Link>

          <Modal
            show={showConfirm}
            onHide={() => setShowConfirm(false)}
            centered
            backdrop="static"
          >
            <Modal.Body>
              <div>Are you sure you want to logout?</div>
              <div className="d-flex justify-content-end gap-2">
                <Button
                  onClick={confirmLogout}
                  style={{ backgroundColor: "#282E3F", border: "none" }}
                >
                  Yes
                </Button>
                <Button
                  variant="secondary"
                  onClick={() => setShowConfirm(false)}
                >
                  No
                </Button>
              </div>
            </Modal.Body>
          </Modal>
        </Nav>
      </div>

      {/* Main content */}
      <div
        className="p-4"
        style={{
          width: "60px",
        }}
      ></div>
      <div className="flex-grow-1 p-4">{renderContent()}</div>
    </div>
  );
}
