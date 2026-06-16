import { Container, Row, Col } from "react-bootstrap";
import { NavLink } from "react-router-dom";
import { FaEnvelope, FaLinkedin, FaWhatsapp } from "react-icons/fa";
import logo from "../assets/logo/logo.png";

const PRODUCT_LINKS = [
  { label: "Overview", href: "/#how-it-works" },
  { label: "Features", href: "/#features" },
  { label: "Outcomes", href: "/#outcomes" },
];

const RESOURCE_LINKS = [
  { label: "Pricing", href: "/#pricing" },
  { label: "Contact", to: "/contact" },
  { label: "About", to: "/about" },
];

const LEGAL_LINKS = [
  { label: "Privacy", href: "/#" },
  { label: "Terms", href: "/#" },
  { label: "Security", href: "/#" },
];

export default function Footer() {
  const year = new Date().getFullYear();

  return (
    <footer className="jc-footer pt-5">
      <Container>
        <Row className="gy-4">
          <Col xs={12} md={4}>
            <div className="d-flex align-items-center gap-2 mb-3">
              <img
                src={logo}
                alt="JobsConfirmed logo"
                height="36"
                width="36"
                style={{ objectFit: "contain" }}
              />
              <span className="fw-bold text-white fs-5">JobsConfirmed</span>
            </div>
            <p className="mb-3" style={{ maxWidth: 320 }}>
              The placement-cell platform that turns job listings into
              referrals — automatically. Built for India's top engineering
              colleges.
            </p>
            <div className="d-flex gap-3">
              <a
                href="mailto:hello@jobsconfirmed.com"
                aria-label="Email JobsConfirmed"
                className="fs-5"
              >
                <FaEnvelope />
              </a>
              <a
                href="https://wa.me/918349312393"
                target="_blank"
                rel="noopener noreferrer"
                aria-label="WhatsApp JobsConfirmed"
                className="fs-5"
              >
                <FaWhatsapp />
              </a>
              <a
                href="https://www.linkedin.com/"
                target="_blank"
                rel="noopener noreferrer"
                aria-label="LinkedIn JobsConfirmed"
                className="fs-5"
              >
                <FaLinkedin />
              </a>
            </div>
          </Col>

          <Col xs={6} md={2}>
            <h6>Product</h6>
            <ul className="list-unstyled mb-0">
              {PRODUCT_LINKS.map((l) => (
                <li key={l.label} className="mb-2">
                  <a href={l.href}>{l.label}</a>
                </li>
              ))}
            </ul>
          </Col>

          <Col xs={6} md={3}>
            <h6>Resources</h6>
            <ul className="list-unstyled mb-0">
              {RESOURCE_LINKS.map((l) => (
                <li key={l.label} className="mb-2">
                  {l.to ? (
                    <NavLink to={l.to}>{l.label}</NavLink>
                  ) : (
                    <a href={l.href}>{l.label}</a>
                  )}
                </li>
              ))}
              <li className="mb-2">
                <a
                  href="mailto:help.jobsconfirmed@gmail.com"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Support
                </a>
              </li>
            </ul>
          </Col>

          <Col xs={12} md={3}>
            <h6>Legal</h6>
            <ul className="list-unstyled mb-0">
              {LEGAL_LINKS.map((l) => (
                <li key={l.label} className="mb-2">
                  <a href={l.href}>{l.label}</a>
                </li>
              ))}
            </ul>
          </Col>
        </Row>

        <hr
          className="my-4"
          style={{ borderColor: "rgba(255,255,255,0.12)" }}
        />

        <Row className="pb-4">
          <Col xs={12} md="auto" className="text-center text-md-start small">
            &copy; {year} JobsConfirmed. All rights reserved.
          </Col>
          <Col className="text-center text-md-end small mt-2 mt-md-0">
            Made for placement cells in India.
          </Col>
        </Row>
      </Container>
    </footer>
  );
}
