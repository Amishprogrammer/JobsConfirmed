import { useEffect, useState } from "react";
import { Container, Button } from "react-bootstrap";
import { apiFetch } from "../utils/APIFetcher";

const BACKEND_API_URL = import.meta.env.VITE_BACKEND_URI;

export default function AccountVerification() {
  const [token, setToken] = useState("");
  const [user, setUser] = useState({});
  const [verifying, setVerifying] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const tokenFromUrl = params.get("token");
    if(!tokenFromUrl) {
      window.location.href = `/`;
      return;
    }
    setToken(tokenFromUrl || "");
  }, []);

  useEffect(() => {
    if (!token) return;
    fetch(`${BACKEND_API_URL}/api/users/account-with-token/${token}`)
    .then((res) => {
      if (!res.ok) {
        throw new Error(`HTTP error! status: ${res.status}`);
      }
      return res.json();
    })
    .then((data) => setUser(data.user))
    .catch((err) => {
      alert("Invalid or expired token");
      console.error("Error fetching user details:", err);
      window.location.href = `/`;
    });
  }, [token]);

  const handleVerify = async () => {
    if (!token) return;
    setVerifying(true);
    const res = await apiFetch(`${BACKEND_API_URL}/api/users/account/verify`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        token: token,
      }),
    });
    setVerifying(false);
    if (res.ok) {
      alert("Account verified successfully! You can now log in.");
      window.location.href = `/login`;
    } else {
      if (res.status === 400) {
        const error = await res.json();
        alert(error.message);
        window.location.href = `/`;
      } else {
        alert("Verification failed. Please try again.");
      }
    }
  };

  return (
    <Container
      className="d-flex flex-column justify-content-center align-items-center"
      style={{
        minHeight: "100vh",
        padding: "40px",
      }}
    >
      {user && <div
        style={{
          maxWidth: "500px",
          width: "100%",
          backgroundColor: "#fff",
          padding: "30px",
          borderRadius: "10px",
          boxShadow: "0 4px 12px rgba(0, 0, 0, 0.5)",
          textAlign: "center",
        }}
      >
        <h1 className="mb-4">Verify {user.name}</h1>
        <Button
          size="lg"
          onClick={handleVerify}
          style={{ padding: "10px 30px", backgroundColor: '#282E3F', border: 'none' }}
          disabled={verifying}
        >
          {verifying ? "Verifying..." : "Verify your Account"}
        </Button>
      </div>
    }
    </Container>
  );
}
