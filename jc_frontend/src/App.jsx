import React from "react";
import Header from "./components/Header";
import Footer from "./components/Footer";
import AuthTabs from "./components/AuthTabs";

export default function App() {
  return (
    <div className="d-flex flex-column min-vh-100">
      <Header />
      <AuthTabs />
      <Footer />
    </div>
  );
}
