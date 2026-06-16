import { useEffect } from "react";
import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import { lazy, Suspense } from "react";
import { ToastProvider } from "./components/common/Toast";

const Header = lazy(() => import("./components/Header"));
const Footer = lazy(() => import("./components/Footer"));
const HomePage = lazy(() => import("./components/HomePage"));
const ProtectedRoute = lazy(() => import("./components/ProtectedRoute"));
const InternalHeader = lazy(() => import("./components/InternalHeader"));
const InternalFooter = lazy(() => import("./components/InternalFooter"));

const AuthTabs = lazy(() => import("./components/AuthTabs"));
const Dashboard = lazy(() => import("./components/Dashboard"));
const AccountVerification = lazy(() =>
  import("./components/AccountVerification")
);
const NotFound = lazy(() => import("./components/NotFound"));
const Contact = lazy(() => import("./components/Contact"));
const About = lazy(() => import("./components/About"));

function RouteFallback() {
  return (
    <div className="d-flex justify-content-center align-items-center min-vh-100">
      <div
        className="spinner-border"
        role="status"
        aria-label="Loading page"
        style={{ color: "var(--jc-navy, #282E3F)" }}
      >
        <span className="visually-hidden">Loading…</span>
      </div>
    </div>
  );
}

export default function App() {
  useEffect(() => {
    // Only prevent the right-click context menu on images (asset protection).
    // Do NOT block copy/cut/paste/dragstart globally — that's hostile UX
    // and trivially bypassed.
    const handleContextMenu = (e) => {
      if (e.target.tagName === "IMG") {
        e.preventDefault();
      }
    };
    document.addEventListener("contextmenu", handleContextMenu);
    return () => document.removeEventListener("contextmenu", handleContextMenu);
  }, []);

  return (
    <Router>
      <ToastProvider>
        <div className="d-flex flex-column min-vh-100">
          <div className="flex-grow-1">
            <Suspense fallback={<RouteFallback />}>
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
                <Route
                  path="/contact"
                  element={
                    <>
                      <Header />
                      <Contact />
                      <Footer />
                    </>
                  }
                />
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
                  path="/verify-account"
                  element={
                    <>
                      <InternalHeader /> <AccountVerification /> <InternalFooter />
                    </>
                  }
                />
                <Route
                  path="*"
                  element={
                    <>
                      <Header /> <NotFound /> <Footer />
                    </>
                  }
                />
              </Routes>
            </Suspense>
          </div>
        </div>
      </ToastProvider>
    </Router>
  );
}
