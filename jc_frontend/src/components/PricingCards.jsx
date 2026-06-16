import React from "react";
import { Container, Row, Col, Button } from "react-bootstrap";
import { FaCheck } from "react-icons/fa";

const PLANS = [
  {
    id: "bronze",
    title: "Bronze",
    price: "1.25",
    cadence: "Lakh/mo",
    summary: "For small placement cells getting started.",
    features: [
      "Up to 1,000 students",
      "Track 25 keywords",
      "Basic analytics dashboard",
      "Email support",
    ],
    cta: { label: "Get Started", to: "/contact" },
    featured: false,
  },
  {
    id: "silver",
    title: "Silver",
    price: "1.50",
    cadence: "Lakh/mo",
    summary: "Best for established cells running active placements.",
    features: [
      "Up to 1,500 students",
      "Track 25 keywords",
      "Advanced analytics",
      "Branch-level dashboards",
      "Priority email support",
    ],
    cta: { label: "Talk to Sales", to: "/contact" },
    featured: true,
  },
  {
    id: "gold",
    title: "Gold",
    price: "2.00",
    cadence: "Lakh/mo",
    summary: "For tier-1 institutes with scale and compliance needs.",
    features: [
      "Up to 2,000 students",
      "Track 25 keywords",
      "Everything in Silver",
      "SLA-backed support",
      "Dedicated success manager",
      "On-prem deployment option",
    ],
    cta: { label: "Request Pricing", to: "/contact" },
    featured: false,
  },
];

function PlanCard({ plan }) {
  return (
    <div className={`jc-pricing-card ${plan.featured ? "is-featured" : ""}`}>
      {plan.featured ? (
        <span className="jc-pricing-badge">Most popular</span>
      ) : null}
      <h3 className="fw-bold mb-1" style={{ color: "var(--jc-navy)" }}>
        {plan.title}
      </h3>
      <p className="text-secondary mb-3" style={{ minHeight: 48 }}>
        {plan.summary}
      </p>
      <div className="d-flex align-items-baseline mb-4">
        <span
          className="fw-bold"
          style={{ fontSize: "2.5rem", color: "var(--jc-text)", lineHeight: 1 }}
        >
          ₹{plan.price}
        </span>
        <span className="ms-2 text-secondary">{plan.cadence}</span>
      </div>
      <ul className="list-unstyled mb-4">
        {plan.features.map((f) => (
          <li key={f} className="d-flex align-items-start mb-2">
            <span
              className="me-2"
              style={{
                color: "var(--jc-accent-dark)",
                marginTop: 4,
                flexShrink: 0,
              }}
            >
              <FaCheck />
            </span>
            <span>{f}</span>
          </li>
        ))}
      </ul>
      <Button
        href={plan.cta.to}
        className={plan.featured ? "jc-btn-primary w-100" : "jc-btn-outline-dark w-100"}
      >
        {plan.cta.label}
      </Button>
    </div>
  );
}

export default function PricingCards() {
  return (
    <section
      id="pricing"
      className="jc-section-pad"
      style={{ background: "var(--jc-neutral-soft)" }}
    >
      <Container>
        <div className="text-center mb-5">
          <span className="jc-eyebrow">Pricing</span>
          <h2 className="jc-section-title">Plans that scale with your cell</h2>
          <p className="jc-section-subtitle">
            Annual contracts. Billed monthly. All plans include onboarding,
            integrations, and audit-ready logs.
          </p>
        </div>
        <Row className="g-4 align-items-stretch">
          {PLANS.map((plan) => (
            <Col xs={12} md={6} lg={4} key={plan.id}>
              <PlanCard plan={plan} />
            </Col>
          ))}
        </Row>
        <p className="text-center text-secondary mt-4 mb-0 small">
          Need something custom?{" "}
          <a href="/contact" style={{ color: "var(--jc-navy)", fontWeight: 600 }}>
            Reach out
          </a>{" "}
          and we'll tailor a plan to your cell.
        </p>
      </Container>
    </section>
  );
}
