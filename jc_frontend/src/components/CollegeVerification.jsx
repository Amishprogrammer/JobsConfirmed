import { useEffect, useState } from "react";
import { Container, Button } from "react-bootstrap";

const BACKEND_API_URL = import.meta.env.VITE_BACKEND_URI;

export default function CollegeVerification() {
  const [token, setToken] = useState("");
  const [college, setCollege] = useState({});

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
    fetch(`${BACKEND_API_URL}/api/colleges/college-with-token/${token}`)
    .then((res) => {
      if (!res.ok) {
        throw new Error(`HTTP error! status: ${res.status}`);
      }
      return res.json();
    })
    .then((data) => setCollege(data.college))
    .catch((err) => {
      alert("Invalid or expired token");
      console.error("Error fetching college details:", err);
      window.location.href = `/`;
    });
  }, [token]);

  const handleVerify = async () => {
    if (!token) return;
    const res = await fetch(`${BACKEND_API_URL}/api/colleges/verify`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        token: token,
      }),
    });
    if (res.ok) {
      alert("College verified successfully! You can now log in.");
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
      {college && <div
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
        <h1 className="mb-4">Verify {college.name}</h1>
        <Button
          size="lg"
          onClick={handleVerify}
          style={{ padding: "10px 30px", backgroundColor: '#282E3F', border: 'none' }}
        >
          Verify your College
        </Button>
      </div>
    }
    </Container>
  );
}
