import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import { lazy, Suspense } from "react";

const Header = lazy(() => import("./components/Header"));
const Footer = lazy(() => import("./components/Footer"));
const HomePage = lazy(() => import("./components/HomePage"));
const ProtectedRoute = lazy(() => import("./components/ProtectedRoute"));
const InternalHeader = lazy(() => import("./components/InternalHeader"));
const InternalFooter = lazy(() => import("./components/InternalFooter"));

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
        <div className="flex-grow-1">
          <Routes>
            <Route path="/" element={
              <>
                <Header />
                <HomePage />
                <Footer />
              </>
            } />
            <Route
              path="/login"
              element={
                <>
                  <InternalHeader /> <AuthTabs /> <InternalFooter />
                </>
              }
            />
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <InternalHeader />
                  <Dashboard />
                  <InternalFooter />
                </ProtectedRoute>
              }
            />
            <Route
              path="/verify-college"
              element={
                <>
                  <InternalHeader /> <CollegeVerification /> <InternalFooter />
                </>
              }
            />
            <Route
              path="*"
              element={
                <>
                  <InternalHeader /> <NotFound /> <InternalFooter />
                </>
              }
            />
          </Routes>
        </div>
      </div>
    </Router>
  );
}
