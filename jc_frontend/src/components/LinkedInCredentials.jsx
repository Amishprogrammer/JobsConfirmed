import { useState, useEffect } from "react";
import { FaArrowLeft } from "react-icons/fa";
import { Button } from "react-bootstrap";
import { apiFetch } from "../utils/APIFetcher";

export default function LinkedInCredentials({
  onBack,
  token,
  BACKEND_API_URL,
  email,
  role,
  college_id,
}) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [alertType, setAlertType] = useState("warning");

  // Credentials are sent as plaintext over HTTPS and encrypted at rest on the
  // server. (The previous client-side AES scheme required downloading the
  // symmetric key, which exposed it to every logged-in user.)

  // Fetch credentials on mount
  useEffect(() => {
    const fetchCredentials = async () => {
      try {
        const response = await apiFetch(
          `${BACKEND_API_URL}/api/students/linkedin/credentials`,
          {
            method: "GET",
            headers: {
              Authorization: `Bearer ${token}`,
              "Content-Type": "application/json",
              Key: JSON.stringify({ email: email, role: role }),
            },
          }
        );

        const creds = await response.json();
        if (creds && creds.updated_at) {
          const daysSinceUpdate =
            (Date.now() - new Date(creds.updated_at)) / (1000 * 60 * 60 * 24);

          if (daysSinceUpdate <= 30) {
            setAlertType("success");
            setMessage(
              `Credentials updated ${Math.floor(
                daysSinceUpdate
              )} days ago. All good!`
            );
          } else if (daysSinceUpdate <= 60) {
            setAlertType("warning");
            setMessage(
              `Credentials were updated ${Math.floor(
                daysSinceUpdate
              )} days ago. Consider updating soon.`
            );
          } else {
            setAlertType("danger");
            setMessage(
              `Credentials are ${Math.floor(
                daysSinceUpdate
              )} days old. Please update your password!`
            );
          }
        } else {
          setMessage("No credentials set yet.");
          setAlertType("warning");
        }
      } catch (error) {
        console.error("Error fetching credentials:", error);
        setMessage("Error fetching credentials.");
        setAlertType("danger");
      }
    };

    fetchCredentials();
  }, [BACKEND_API_URL, college_id, token]);

  // Handle update / create credentials
  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const response = await apiFetch(
        `${BACKEND_API_URL}/api/students/linkedin/credentials`,
        {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
            Key: JSON.stringify({ email: email, role: role }),
          },
          body: JSON.stringify({ username, password }),
        }
      );

      const creds = await response.json();
      if (creds && creds.updated_at) {
        const daysSinceUpdate =
          (Date.now() - new Date(creds.updated_at)) / (1000 * 60 * 60 * 24);

        if (daysSinceUpdate <= 30) {
          setAlertType("success");
          setMessage(
            `Credentials updated ${Math.floor(
              daysSinceUpdate
            )} days ago. All good!`
          );
        } else if (daysSinceUpdate <= 60) {
          setAlertType("warning");
          setMessage(
            `Credentials were updated ${Math.floor(
              daysSinceUpdate
            )} days ago. Consider updating soon.`
          );
        } else {
          setAlertType("danger");
          setMessage(
            `Credentials are ${Math.floor(
              daysSinceUpdate
            )} days old. Please update your password!`
          );
        }
      } else {
        setMessage("No credentials set yet.");
        setAlertType("warning");
      }
    } catch (error) {
      console.error("Error fetching credentials:", error);
      setMessage("Error fetching credentials.");
      setAlertType("danger");
    } finally {
      setLoading(false);
      setUsername("");
      setPassword("");
    }
  };

  return (
    <>
      <Button onClick={onBack} className="mb-3" style={{ backgroundColor: '#282E3F', border: 'none' }}>
        <FaArrowLeft className="me-2" /> Back
      </Button>
      <div
        className="w-100 border rounded shadow-sm p-2 text-white mb-2 mt-4"
        style={{ backgroundColor: "#282E3F" }}
      >
        <h4 className="mb-0 text-center">Manage Your LinkedIn Credentials</h4>
      </div>

      <div
        className="container-fluid mt-4 border p-3 rounded"
        style={{ backgroundColor: "#F8F9FA" }}
      >
        {message && (
          <div className={`alert alert-${alertType}`} role="alert">
            {message}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="mb-3">
            <label>Username</label>
            <input
              type="text"
              className="form-control"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
            />
          </div>
          <div className="mb-3">
            <label>Password</label>
            <input
              type="password"
              className="form-control"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>
          <button
            type="submit"
            className="btn text-white"
            style={{ backgroundColor: "#282E3F" }}
            disabled={loading}
          >
            {loading ? "Saving..." : "Update Credentials"}
          </button>
        </form>
      </div>
    </>
  );
}
