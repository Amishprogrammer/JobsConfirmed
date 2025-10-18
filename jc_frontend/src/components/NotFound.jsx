import React, { useState } from "react";
import { motion } from "framer-motion";
import { Container, Row, Col, Button } from "react-bootstrap";

export default function NotFound({ onGoHome }) {
  const [hovered, setHovered] = useState(false);

  const handleGoHome = (e) => {
    e.preventDefault();
    if (typeof onGoHome === "function") return onGoHome();
    window.location.href = "/";
  };

  return (
    <div className="d-flex align-items-center justify-content-center min-vh-100 text-center p-4" style={{ backgroundColor: '#EBECF2' }}>
      <Container fluid="md" className="bg-white shadow-lg rounded-4 p-5">
        <Row className="align-items-center justify-content-center text-center">
          <Col xs={12} md="auto" className="mb-4 mb-md-0">
            <motion.h1
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ type: "spring", stiffness: 160, damping: 12 }}
              className="display-1 fw-bold text-dark"
            >
              404
            </motion.h1>
          </Col>

          <Col xs={12} md="auto" className="d-flex justify-content-center">
            <motion.div
              initial={{ y: 8, rotate: -3 }}
              animate={{ y: 0, rotate: 0 }}
              transition={{ type: "spring", stiffness: 120, damping: 14 }}
              style={{ width: 200, height: 200, cursor: 'pointer' }}
              onMouseEnter={() => setHovered(true)}
              onMouseLeave={() => setHovered(false)}
            >
              <motion.svg
                viewBox="0 0 200 200"
                width="100%"
                height="100%"
                animate={hovered ? { y: [0, -8, 0], rotate: [0, 2, -2, 0] } : { y: 0, rotate: 0 }}
                transition={{ repeat: hovered ? Infinity : 0, duration: 2, ease: "easeInOut" }}
              >
                <defs>
                  <linearGradient id="g1" x1="0" x2="1">
                    <stop offset="0%" stopColor="#60a5fa" />
                    <stop offset="100%" stopColor="#7c3aed" />
                  </linearGradient>
                </defs>
                <ellipse cx="100" cy="170" rx="60" ry="10" fill="#000" opacity="0.08" />
                <g transform="translate(30,40)">
                  <rect x="0" y="40" width="120" height="70" rx="12" fill="#fff" stroke="#e6e7ee" strokeWidth="3" />
                  <path d="M0 40 L60 10 L120 40" fill="#f8fafc" stroke="#e6e7ee" strokeWidth="3" />
                  <g transform="translate(70,50) rotate(-15)">
                    <circle cx="0" cy="0" r="18" fill="url(#g1)" opacity="0.12" stroke="#7c3aed" strokeWidth="3" />
                    <circle cx="0" cy="0" r="9" fill="#fff" />
                    <rect x="18" y="14" width="36" height="6" rx="3" fill="#7c3aed" transform="rotate(40 36 17)" />
                  </g>
                  <rect x="10" y="10" width="36" height="28" rx="6" fill="#ffd8a8" stroke="#f59e0b" strokeWidth="2" />
                  <path d="M18 20 q6 5 18 0" stroke="#92400e" strokeWidth="2" fill="none" />
                </g>
                <g transform="translate(120,18)">
                  <circle cx="10" cy="10" r="10" fill="#f1f5f9" />
                  <circle cx="28" cy="6" r="14" fill="#fff" />
                  <circle cx="44" cy="14" r="10" fill="#f8fafc" />
                  <path d="M20 28 q-2 6 -8 10" stroke="#cbd5e1" strokeWidth="2" fill="none" />
                </g>
                <g transform="translate(92,68)">
                  <rect x="0" y="0" width="46" height="40" rx="8" fill="#f8fafc" stroke="#9ca3af" strokeWidth="3" />
                  <circle cx="12" cy="17" r="5" fill="#0f172a" />
                  <circle cx="34" cy="17" r="5" fill="#0f172a" />
                  <rect x="16" y="27" width="14" height="4" rx="2" fill="#ef4444" />
                  <line x1="38" y1="-6" x2="28" y2="4" stroke="#6b7280" strokeWidth="3" strokeLinecap="round" />
                  <circle cx="38" cy="-6" r="4" fill="#f97316" />
                  <rect x="8" y="44" width="30" height="26" rx="6" fill="#eef2ff" stroke="#6366f1" strokeWidth="2" />
                  <rect x="-6" y="54" width="14" height="6" rx="3" fill="#f8fafc" stroke="#c7d2fe" strokeWidth="2" />
                  <rect x="46" y="54" width="18" height="6" rx="3" fill="#f8fafc" stroke="#c7d2fe" strokeWidth="2" />
                  <g transform="translate(62,48) rotate(12)">
                    <rect x="0" y="0" width="40" height="22" rx="6" fill="#fff" stroke="#e5e7eb" strokeWidth="2" />
                    <text x="20" y="15" fontSize="10" textAnchor="middle" fill="#374151" fontFamily="sans-serif">nothing here</text>
                  </g>
                </g>
              </motion.svg>
            </motion.div>
          </Col>
        </Row>

        <Row className="mt-5">
          <Col>
            <h2 className="fw-semibold text-dark">Looks like nothing was found here.</h2>
            <p className="text-secondary mb-4">This page has been removed or could not be found.</p>
            <Button onClick={handleGoHome} className="px-4 py-2" style={{ backgroundColor: '#282E3F', border: 'none' }}>
              Go back to homepage
            </Button>
          </Col>
        </Row>
      </Container>
    </div>
  );
}