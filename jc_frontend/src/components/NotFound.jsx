import React from "react";
// eslint-disable-next-line no-unused-vars
import { motion } from "framer-motion";
import { Container, Row, Col, Button } from "react-bootstrap";
import { NavLink } from "react-router-dom";

export default function NotFound() {
  return (
    <section
      className="d-flex align-items-center"
      style={{
        background: "var(--jc-neutral-soft)",
        minHeight: "calc(100vh - 64px)",
        paddingTop: "calc(64px + 2rem)",
        paddingBottom: "3rem",
      }}
    >
      <Container>
        <Row className="justify-content-center align-items-center g-4">
          <Col xs={12} md={6} className="text-center text-md-start">
            <motion.div
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, ease: "easeOut" }}
            >
              <span className="jc-eyebrow">Error 404</span>
              <h1
                className="fw-bold mb-3"
                style={{ fontSize: "clamp(2rem, 5vw, 3rem)" }}
              >
                We couldn't find that page.
              </h1>
              <p
                className="text-secondary mb-4"
                style={{ fontSize: "1.05rem", maxWidth: 460 }}
              >
                The link may be broken or the page might have been moved.
                Let's get you back to safer ground.
              </p>
              <div className="d-flex flex-column flex-sm-row gap-3 justify-content-center justify-content-md-start">
                <Button as={NavLink} to="/" className="jc-btn-primary px-4 py-2">
                  Back to homepage
                </Button>
                <Button
                  as={NavLink}
                  to="/contact"
                  className="jc-btn-outline-dark px-4 py-2"
                >
                  Contact support
                </Button>
              </div>
            </motion.div>
          </Col>
          <Col xs={12} md={6} className="d-flex justify-content-center">
            <motion.div
              initial={{ opacity: 0, scale: 0.92 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{
                type: "spring",
                stiffness: 140,
                damping: 14,
                delay: 0.1,
              }}
              style={{ width: "min(420px, 90%)" }}
            >
              <NotFoundIllustration />
            </motion.div>
          </Col>
        </Row>
      </Container>
    </section>
  );
}

function NotFoundIllustration() {
  return (
    <svg
      viewBox="0 0 480 320"
      width="100%"
      height="auto"
      role="img"
      aria-label="Page not found illustration"
    >
      <defs>
        <linearGradient id="jcBg" x1="0" x2="1" y1="0" y2="1">
          <stop offset="0%" stopColor="#EBECF2" />
          <stop offset="100%" stopColor="#ffffff" />
        </linearGradient>
        <linearGradient id="jcAccent" x1="0" x2="1">
          <stop offset="0%" stopColor="#DEDA6A" />
          <stop offset="100%" stopColor="#c5c14e" />
        </linearGradient>
      </defs>

      {/* Floor */}
      <ellipse cx="240" cy="290" rx="180" ry="14" fill="#000" opacity="0.06" />

      {/* Background blob */}
      <circle cx="240" cy="160" r="130" fill="url(#jcBg)" />

      {/* 4 0 4 — stylized */}
      <g fontFamily="Mulish, system-ui, sans-serif" fontWeight="800">
        <text
          x="100"
          y="190"
          fontSize="120"
          fill="#282E3F"
        >
          4
        </text>
        <circle cx="240" cy="155" r="52" fill="#282E3F" />
        <circle cx="240" cy="155" r="32" fill="url(#jcAccent)" />
        <circle cx="240" cy="155" r="12" fill="#282E3F" />
        <text
          x="298"
          y="190"
          fontSize="120"
          fill="#282E3F"
        >
          4
        </text>
      </g>

      {/* Floating doc icons */}
      <g transform="translate(60,70)">
        <rect
          x="0"
          y="0"
          width="36"
          height="46"
          rx="6"
          fill="#fff"
          stroke="#d9dbe5"
          strokeWidth="2"
        />
        <rect x="6" y="10" width="24" height="3" rx="1.5" fill="#d9dbe5" />
        <rect x="6" y="18" width="18" height="3" rx="1.5" fill="#d9dbe5" />
        <rect x="6" y="26" width="22" height="3" rx="1.5" fill="#d9dbe5" />
      </g>
      <g transform="translate(390,80)">
        <rect
          x="0"
          y="0"
          width="36"
          height="46"
          rx="6"
          fill="#fff"
          stroke="#d9dbe5"
          strokeWidth="2"
        />
        <rect x="6" y="10" width="24" height="3" rx="1.5" fill="#d9dbe5" />
        <rect x="6" y="18" width="18" height="3" rx="1.5" fill="#d9dbe5" />
      </g>

      {/* Search icon (lower-left) */}
      <g transform="translate(80,220)">
        <circle cx="14" cy="14" r="14" fill="#fff" stroke="#282E3F" strokeWidth="3" />
        <line
          x1="24"
          y1="24"
          x2="36"
          y2="36"
          stroke="#282E3F"
          strokeWidth="4"
          strokeLinecap="round"
        />
      </g>
    </svg>
  );
}
