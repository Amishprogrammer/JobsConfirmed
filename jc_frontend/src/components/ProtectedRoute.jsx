import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";

const BACKEND_API_URL = import.meta.env.VITE_BACKEND_URI;

function ProtectedRoute({ children }) {
  const [isAuthenticated, setIsAuthenticated] = useState(null);

  useEffect(() => {
    const checkAuth = async () => {
      try {
        const token = localStorage.getItem("token")
        if (!token) {
          setIsAuthenticated(false);
          return;
        }

        const res = await fetch(`${BACKEND_API_URL}/api/auth/validate`, {
          method: "GET",
          headers: {
            Authorization: `Bearer ${token}`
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
    return <div>Loading...</div>;
  }

  return isAuthenticated ? children : <Navigate to="/" />;
}

export default ProtectedRoute;
