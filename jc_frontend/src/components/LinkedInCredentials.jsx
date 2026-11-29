// DEPRECATED (2026-09-20): removed from StudentAdministration.jsx's menu
// -- this form collected a student's LinkedIn username/password for
// central storage (POST/GET /api/students/linkedin/credentials, both now
// 410 Gone server-side), and nothing in the automation pipeline ever
// actually read the stored credentials back out. Superseded by a
// LinkedIn session captured once, locally, on the student's own machine
// (see jc_scripts/core/linkedin/helpers/linkedin_session_setup.py). Left
// in the tree only in case anything here needs to be referenced later;
// it is no longer reachable from the app.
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

// Helpers
function uint8ToBase64(u8) {
  return btoa(String.fromCharCode(...u8));
}

function base64ToUint8(b64) {
  return Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
}

// Encrypt in browser with AES-GCM and return cipher + iv + tag separately
async function encryptAES(plaintext, base64Key) {
  const enc = new TextEncoder();
  const data = enc.encode(plaintext);

  const iv = window.crypto.getRandomValues(new Uint8Array(12));
  const keyBytes = base64ToUint8(base64Key);

  const key = await window.crypto.subtle.importKey(
    "raw",
    keyBytes,
    { name: "AES-GCM" },
    false,
    ["encrypt"]
  );

  const encryptedBuffer = await window.crypto.subtle.encrypt(
    { name: "AES-GCM", iv },
    key,
    data
  );

  // AES-GCM appends auth tag at the end of ciphertext
  const encryptedBytes = new Uint8Array(encryptedBuffer);
  const tagLength = 16; // AES-GCM default auth tag length in bytes
  const cipher = encryptedBytes.slice(0, encryptedBytes.length - tagLength);
  const authTag = encryptedBytes.slice(encryptedBytes.length - tagLength);

  return {
    iv: uint8ToBase64(iv),
    cipher: uint8ToBase64(cipher),
    authTag: uint8ToBase64(authTag),
  };
}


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
      const res = await apiFetch(`${BACKEND_API_URL}/api/keys/get-public-key`, {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
          Key: JSON.stringify({ email: email, role: role }),
        },
      });
      const data = await res.json();
      const publicKey = data.key;

      const encryptedUsername = await encryptAES(username, publicKey);
      const encryptedPassword = await encryptAES(password, publicKey);
      const response = await apiFetch(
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
