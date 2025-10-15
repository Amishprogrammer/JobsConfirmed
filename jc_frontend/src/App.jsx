import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import { lazy, Suspense } from "react";
import Header from "./components/Header";
import Footer from "./components/Footer";
import ProtectedRoute from "./components/ProtectedRoute";

const AuthTabs = lazy(() => import("./components/AuthTabs"));
const Dashboard = lazy(() => import("./components/Dashboard"));
const CollegeVerification = lazy(() =>
  import("./components/CollegeVerification")
);
const NotFound = lazy(() => import("./components/NotFound"));

export default function App() {
  return (
    <Router>
      <div className="d-flex flex-column min-vh-100">
        <Header />
        <div className="flex-grow-1">
          <Routes>
            <Route
              path="/"
              element={<h1>Welcome to the Home Page</h1>}
            />
            <Route path="/login" element={<AuthTabs />} />
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <Dashboard />
                </ProtectedRoute>
              }
            />
            <Route path="/verify-college" element={<CollegeVerification />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </div>
        <Footer />
      </div>
    </Router>
  );
}
