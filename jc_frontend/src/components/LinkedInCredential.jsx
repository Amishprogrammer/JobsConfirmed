import React, { useState, useEffect } from "react";
import axios from "axios";
import JSEncrypt from "jsencrypt";

export default function LinkedInCredential({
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
  const [lastUpdated, setLastUpdated] = useState(null);
  const [alertType, setAlertType] = useState("warning");

  // Fetch credentials on mount
  useEffect(() => {
    const fetchCredentials = async () => {
      try {
        const res = await fetch(`${BACKEND_API_URL}/api/keys/get-public-key`, {
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
            Key: JSON.stringify({ email: email, role: role }),
          },
        });
        const data = await res.json();
        const publicKey = data.key;

        // Encrypt credentials
        const encryptor = new JSEncrypt();
        encryptor.setPublicKey(publicKey);

        const encryptedUsername = encryptor.encrypt(username);
        const encryptedPassword = encryptor.encrypt(password);
        const response = await fetch(
          `${BACKEND_API_URL}/api/students/linkedin/credentials`,
          {
            method: "GET",
            headers: {
              Authorization: `Bearer ${token}`,
              "Content-Type": "application/json",
              Key: JSON.stringify({ email: email, role: role }),
            }
          }
        );

        const creds = await response.json();
        if (creds && creds.updated_at) {
          setLastUpdated(creds.updated_at);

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
      const res = await fetch(`${BACKEND_API_URL}/api/keys/get-public-key`, {
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
            Key: JSON.stringify({ email: email, role: role }),
          },
        });
        const data = await res.json();
        const publicKey = data.key;

        // Encrypt credentials
        const encryptor = new JSEncrypt();
        encryptor.setPublicKey(publicKey);

        const encryptedUsername = encryptor.encrypt(username);
        const encryptedPassword = encryptor.encrypt(password);
        const response = await fetch(
          `${BACKEND_API_URL}/api/students/linkedin/credentials`,
          {
            method: "POST",
            headers: {
              Authorization: `Bearer ${token}`,
              "Content-Type": "application/json",
              Key: JSON.stringify({ email: email, role: role }),
            },
            body: JSON.stringify({
              username: encryptedUsername,
              password: encryptedPassword,
            }),
          }
        );

        const creds = await response.json();
        if (creds && creds.username) {
          setUsername(creds.username);
          setLastUpdated(creds.updated_at);

          const daysSinceUpdate =
            (Date.now() - new Date(lastUpdated)) / (1000 * 60 * 60 * 24);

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
    }
  };

  return (
    <>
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
