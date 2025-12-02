import { useState } from "react";
import { Button, Form, InputGroup, Alert } from "react-bootstrap";
import { FaArrowLeft, FaEye } from "react-icons/fa";
import { useNavigate } from "react-router-dom";

export default function ChangePassword({
  onBack,
  BACKEND_API_URL,
  token,
  email,
  role,
  college_id,
  user_permissions,
}) {
  const navigate = useNavigate();
  
  const [showPassword, setShowPassword] = useState(false);
  const [authData, setAuthData] = useState({
    password: "",
    confirmPassword: "",
  });

  const [message, setMessage] = useState(null);
  const [loading, setLoading] = useState(false);

  let hideTimeout = null;
  const handleShowPassword = () => {
    setShowPassword((prev) => !prev);
    clearTimeout(hideTimeout);
    hideTimeout = setTimeout(() => {
      setShowPassword((prev) => !prev);
    }, 500);
  };

  const handleAuthChange = (e) => {
    setAuthData({
      ...authData,
      [e.target.name]: e.target.value,
    });
  };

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

  const handlePasswordChange = async (e) => {
    e.preventDefault();

    // 1️⃣ Validate password match
    if (authData.password !== authData.confirmPassword) {
      setMessage({ type: "danger", text: "Passwords do not match!" });
      return;
    }

    // 2️⃣ Confirm with user
    const confirmed = window.confirm(
      "Changing your password will log you out from all devices. Do you want to continue?"
    );
    if (!confirmed) return; // Stop if user cancels

    setLoading(true);
    setMessage(null);

    try {
      // 2️⃣ API call to update password
      const response = await fetch(`${BACKEND_API_URL}/api/users/account/change-password`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
          Key: JSON.stringify({ email: email, role: role }),
        },
        body: JSON.stringify({
          email,
          password: btoa(authData.password),
          role,
          college_id,
          user_permissions,
        }),
      });

      const data = await response.json();

      if (response.ok) {
        setMessage({ type: "success", text: "Password updated successfully!" });
        setAuthData({ password: "", confirmPassword: "" });
        handleLogout();
      } else {
        setMessage({ type: "danger", text: data.message || "Update failed" });
      }
    } catch (err) {
      setMessage({ type: "danger", text: "Network error. Try again!" });
    }

    setLoading(false);
  };

  return (
    <>
      {/* Back Button */}
      <div className="d-flex justify-content-between align-items-center mb-2">
        <Button
          onClick={onBack}
          style={{ backgroundColor: "#282E3F", border: "none" }}
        >
          <FaArrowLeft className="me-2" /> Back
        </Button>
      </div>

      {/* Heading */}
      <div
        className="w-100 border rounded shadow-sm p-2 text-white mb-3"
        style={{ backgroundColor: "#282E3F" }}
      >
        <h4 className="mb-0 text-center">Update Password</h4>
      </div>
      <div
        className="d-flex flex-column justify-content-center align-items-center flex-grow-1 w-100 p-4"
        style={{ minHeight: "60vh" }}
      >
        <div className="card p-5 shadow w-100" style={{ maxWidth: "400px" }}>
          <h3 className="text-center mb-3">Change Password</h3>

          {message && <Alert variant={message.type}>{message.text}</Alert>}

          <Form onSubmit={handlePasswordChange}>
            {/* Password */}
            <Form.Group className="mb-3">
              <InputGroup>
                <Form.Control
                  type={showPassword ? "text" : "password"}
                  name="password"
                  placeholder="New Password"
                  value={authData.password}
                  onChange={handleAuthChange}
                  minLength={8}
                  maxLength={24}
                  pattern="^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@#$%^&*])[A-Za-z\d@#$%^&*]{8,24}$"
                  title="Password must be 8-24 characters, include uppercase, lowercase, a number, and a special character."
                  required
                />
                <InputGroup.Text
                  onClick={handleShowPassword}
                  style={{ cursor: "pointer" }}
                >
                  <FaEye />
                </InputGroup.Text>
              </InputGroup>
            </Form.Group>

            {/* Confirm Password */}
            <Form.Group className="mb-3">
              <InputGroup>
                <Form.Control
                  type={showPassword ? "text" : "password"}
                  name="confirmPassword"
                  placeholder="Confirm Password"
                  value={authData.confirmPassword}
                  onChange={handleAuthChange}
                  required
                />
                <InputGroup.Text
                  onClick={handleShowPassword}
                  style={{ cursor: "pointer" }}
                >
                  <FaEye />
                </InputGroup.Text>
              </InputGroup>
            </Form.Group>

            {/* Submit Button */}
            <Button
              type="submit"
              className="border-0 w-100 mb-2"
              style={{ backgroundColor: "#282E3F" }}
              disabled={loading}
            >
              {loading ? "Updating..." : "Update Password"}
            </Button>
          </Form>
        </div>
      </div>
    </>
  );
}
