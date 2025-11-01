import { useEffect } from "react";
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
const Contact = lazy(() => import("./components/Contact"));
const About = lazy(() => import("./components/About"));

export default function App() {
  useEffect(() => {
    const handleContextMenu = (e) => {
      if (e.target.tagName === "IMG") {
        e.preventDefault();
      }
    };
    document.addEventListener("contextmenu", handleContextMenu);
    return () => document.removeEventListener("contextmenu", handleContextMenu);
  }, []);

  useEffect(() => {
    const blockEvent = (e) => e.preventDefault();

    document.addEventListener("contextmenu", blockEvent);
    document.addEventListener("copy", blockEvent);
    document.addEventListener("cut", blockEvent);
    document.addEventListener("paste", blockEvent);
    document.addEventListener("dragstart", blockEvent);

    return () => {
      document.removeEventListener("contextmenu", blockEvent);
      document.removeEventListener("copy", blockEvent);
      document.removeEventListener("cut", blockEvent);
      document.removeEventListener("paste", blockEvent);
      document.removeEventListener("dragstart", blockEvent);
    };
  }, []);

  return (
    <Router>
      <div className="d-flex flex-column min-vh-100">
        <div className="flex-grow-1">
          <Routes>
            <Route
              path="/"
              element={
                <>
                  <Header />
                  <HomePage />
                  <Footer />
                </>
              }
            />
            {/* <Route
              path="/contact"
              element={
                <>
                  <Header />
                  <Contact />
                  <Footer />
                </>
              }
            /> */}
            <Route
              path="/about"
              element={
                <>
                  <Header />
                  <About />
                  <Footer />
                </>
              }
            />
            {/* <Route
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
            /> */}
            <Route
              path="*"
              element={
                <>
                  <Header /> <NotFound /> <Footer />
                </>
              }
            />
          </Routes>
        </div>
      </div>
    </Router>
  );
}
