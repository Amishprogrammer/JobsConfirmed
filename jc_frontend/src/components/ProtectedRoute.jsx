import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { Spinner } from "react-bootstrap";
import { apiFetch } from "../utils/APIFetcher";

const BACKEND_API_URL = import.meta.env.VITE_BACKEND_URI;

function ProtectedRoute({ children }) {
  const [isAuthenticated, setIsAuthenticated] = useState(null);

  useEffect(() => {
    const checkAuth = async () => {
      try {
        const token = localStorage.getItem("token");
        const role = localStorage.getItem("role");
        const data = JSON.parse(localStorage.getItem("user"));
        if (!token) {
          setIsAuthenticated(false);
          return;
        }
        const res = await apiFetch(`${BACKEND_API_URL}/api/auth/validate`, {
          method: "GET",
          headers: {
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: data.email, role: role }),
          },
        });

        if (res.ok) {
          setIsAuthenticated(true);
        } else {
          setIsAuthenticated(false);
        }
      } catch (err) {
        setIsAuthenticated(false);
      }
    };

    checkAuth();
  }, []);

  if (isAuthenticated === null) {
    return (
      <div className="text-center mt-5">
        <Spinner animation="border" />
      </div>
    );
  }

  return isAuthenticated ? children : <Navigate to="/login" />;
}

export default ProtectedRoute;
