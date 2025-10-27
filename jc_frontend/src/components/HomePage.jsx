import React from "react";
import { lazy } from "react";
import { Button } from "react-bootstrap";
import landingPageBackgroundImageForOverlay from "../assets/images/landingPageBackgroundImageForOverlay.png";

const Typewriter = lazy(() => import("./TypeWriter"));
const PricingCards = lazy(() => import("./PricingCards"));

const scrollToNextSection = () => {
  const nextSection = document.getElementById("next-section");
  if (nextSection) {
    nextSection.scrollIntoView({ behavior: "smooth" });
  }
};

export default function HomePage() {
  return (
    <>
      <div
        className="container-fluid pt-5 text-center"
        style={{ minHeight: "85vh", backgroundColor: "#282E3F" }}
      >
        <div
          className="text-white fw-bold"
          style={{ fontSize: "clamp(1.5rem, 5vw, 4rem)" }}
        >
          Welcome to JobsConfirmed
        </div>

        <Typewriter text={"Empowering Careers, Connecting Futures"} />
        <div className="text-white fs-2">
          Your gateway to exciting job opportunities.
        </div>
        <Button
          className="btn btn-outline-light mt-5 mb-5"
          onClick={scrollToNextSection}
          style={{
            transform: "translateX(-50%)",
            alignItems: "center",
            justifyContent: "center",
            width: "40px",
            height: "100px",
            borderRadius: "40px",
            padding: 0,
            zIndex: 2,
            border: "2px solid white",
            fontWeight: "bold",
            fontSize: "1.5rem",
            backgroundColor: "#282E3F",
          }}
          onMouseEnter={(e) => (e.currentTarget.style.color = "#fff")}
          onMouseLeave={(e) => (e.currentTarget.style.color = "#fff")}
        >
          ↓
        </Button>
      </div>
      <div
        id="next-section"
        style={{
          position: "relative",
          minHeight: "589px",
          backgroundImage: `url(${landingPageBackgroundImageForOverlay})`,
          backgroundSize: "cover",
          backgroundPosition: "center",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          color: "white",
          textAlign: "center",
        }}
      >
        {/* Overlay */}
        <div
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            width: "100%",
            height: "100%",
            backgroundColor: "rgba(40, 46, 63, 0.95)",
            zIndex: 1,
          }}
        ></div>

        {/* Content */}
        <div style={{ position: "relative", zIndex: 2, padding: "0 20px" }}>
          <h1 className="display-4 fw-bold mt-4">
            <span
              style={{ borderLeft: "3px solid #DEDA6A", paddingLeft: "10px" }}
            >
              Aggregating top-notch job opportunities
            </span>
          </h1>
          <ul className="list-unstyled mt-4">
            <li className="fs-4 mt-3">Curated for Quality</li>
            <li className="fs-4 mt-3">Save Time & Effort</li>
            <li className="fs-4 mt-3">Stay Ahead of Opportunities</li>
            <li className="fs-4 mt-3">Personalized Alerts & Recommendations</li>
            <li className="fs-4 mt-3">Centralized Tracking</li>
          </ul>
        </div>
      </div>
      {/* <PricingCards /> */}
    </>
  );
}
