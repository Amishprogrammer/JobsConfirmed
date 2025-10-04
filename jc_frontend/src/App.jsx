import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import { lazy, Suspense } from "react";
import Header from "./components/Header";
import Footer from "./components/Footer";
import ProtectedRoute from "./components/ProtectedRoute";
import { Spinner } from "react-bootstrap";

const AuthTabs = lazy(() => import("./components/AuthTabs"));
const Dashboard = lazy(() => import("./components/Dashboard"));
const CollegeVerification = lazy(() =>
  import("./components/CollegeVerification")
);

export default function App() {
  return (
    <Router>
      <div className="d-flex flex-column min-vh-100">
        <Header />
        <div className="flex-grow-1">
          <Suspense
            fallback={
              <div className="text-center mt-5">
                <Spinner animation="border" />
              </div>
            }
          >
            <Routes>
              <Route path="/" element={<AuthTabs />} />
              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <Dashboard />
                  </ProtectedRoute>
                }
              />
              <Route path="/verify-college" element={<CollegeVerification />} />
            </Routes>
          </Suspense>
        </div>
        <Footer />
      </div>
    </Router>
  );
}
