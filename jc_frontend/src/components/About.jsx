import React from "react";
import { Container, Row, Col, Button } from "react-bootstrap";
// eslint-disable-next-line no-unused-vars
import { motion } from "framer-motion";
import {
  FaBullseye,
  FaShieldAlt,
  FaHandshake,
  FaUserCircle,
} from "react-icons/fa";

const fadeInUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.5, ease: "easeOut" } },
};

const VALUES = [
  {
    icon: FaBullseye,
    title: "Outcomes over features",
    body: "We measure success by placements, not dashboards. Every feature ships only if it moves the placement needle.",
  },
  {
    icon: FaShieldAlt,
    title: "Institutional trust",
    body: "Audit-ready logs, granular access controls, and zero student-data resale. We're built for procurement reviews.",
  },
  {
    icon: FaHandshake,
    title: "Partnership, not vendorship",
    body: "Quarterly business reviews, named success managers, and roadmap input from our partner colleges.",
  },
];

const TEAM = [
  { name: "Member name", role: "Founder & Product" },
  { name: "Member name", role: "Engineering Lead" },
  { name: "Member name", role: "Partnerships" },
];

export default function About() {
  return (
    <>
      {/* Hero */}
      <section
        className="text-white"
        style={{
          background: "var(--jc-navy)",
          paddingTop: "calc(64px + 4rem)",
          paddingBottom: "4rem",
        }}
      >
        <Container>
          <Row className="justify-content-center text-center">
            <Col xs={12} lg={9}>
              <motion.div
                initial="hidden"
                animate="visible"
                variants={fadeInUp}
              >
                <span
                  className="jc-eyebrow"
                  style={{ color: "var(--jc-accent)" }}
                >
                  About JobsConfirmed
                </span>
                <h1
                  className="fw-bold mb-3"
                  style={{ fontSize: "clamp(2rem, 4.5vw, 3rem)" }}
                >
                  Closing the gap between job listings and real referrals
                </h1>
                <p
                  className="mx-auto mb-0"
                  style={{
                    maxWidth: 720,
                    color: "rgba(255,255,255,0.8)",
                    fontSize: "1.1rem",
                  }}
                >
                  We help placement cells run modern, referral-led hiring at
                  institutional scale — without burning out their teams.
                </p>
              </motion.div>
            </Col>
          </Row>
        </Container>
      </section>

      {/* Mission */}
      <section className="jc-section-pad" style={{ background: "#fff" }}>
        <Container>
          <Row className="justify-content-center text-center">
            <Col xs={12} lg={8}>
              <span className="jc-eyebrow">Our mission</span>
              <h2 className="jc-section-title">
                Make a referral as easy to ask for as an application
              </h2>
              <p className="text-secondary" style={{ fontSize: "1.05rem" }}>
                Indian engineering talent is world-class. The bottleneck isn't
                ability — it's distribution. Job listings live on one platform,
                relevant alumni on another, outreach in a third, and placement
                officers stitch it all together by hand. JobsConfirmed is the
                first platform that unifies the pipeline, so placement cells
                can focus on students, not spreadsheets.
              </p>
            </Col>
          </Row>
        </Container>
      </section>

      {/* Origin story */}
      <section
        className="jc-section-pad"
        style={{ background: "var(--jc-neutral-soft)" }}
      >
        <Container>
          <Row className="align-items-center g-4">
            <Col xs={12} md={6}>
              <span className="jc-eyebrow">Origin</span>
              <h2 className="jc-section-title">From frustration to pipeline</h2>
              <p className="text-secondary">
                JobsConfirmed started when our founders watched a friend's
                placement cell spend three days a week copying job links into
                a spreadsheet, only to send them to students who'd never get
                a callback without an inside referral.
              </p>
              <p className="text-secondary mb-0">
                We built the first version as a weekend tool. Two semesters
                later, it was running placements at multiple campuses. Today
                it's an institutional product, designed alongside the
                placement officers who use it daily.
              </p>
            </Col>
            <Col xs={12} md={6}>
              <div
                className="jc-card-elevated p-4 p-md-5"
                style={{ background: "var(--jc-navy)", color: "#fff", border: "none" }}
              >
                <div
                  className="jc-eyebrow"
                  style={{ color: "var(--jc-accent)" }}
                >
                  At a glance
                </div>
                <ul className="list-unstyled mb-0">
                  {[
                    "Cross-platform job aggregation",
                    "Alumni & referrer discovery",
                    "Automated referral outreach",
                    "RBAC, audit logs, on-prem option",
                  ].map((line) => (
                    <li
                      key={line}
                      className="d-flex align-items-start mb-2"
                      style={{ color: "rgba(255,255,255,0.88)" }}
                    >
                      <span
                        aria-hidden="true"
                        style={{
                          width: 6,
                          height: 6,
                          borderRadius: "50%",
                          background: "var(--jc-accent)",
                          marginTop: 10,
                          marginRight: 12,
                          flexShrink: 0,
                        }}
                      />
                      {line}
                    </li>
                  ))}
                </ul>
              </div>
            </Col>
          </Row>
        </Container>
      </section>

      {/* Values */}
      <section className="jc-section-pad" style={{ background: "#fff" }}>
        <Container>
          <div className="text-center mb-5">
            <span className="jc-eyebrow">Values</span>
            <h2 className="jc-section-title">What we hold ourselves to</h2>
          </div>
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, amount: 0.2 }}
            transition={{ staggerChildren: 0.1 }}
          >
            <Row className="g-4">
              {VALUES.map((v) => (
                <Col xs={12} md={4} key={v.title}>
                  <motion.div
                    variants={fadeInUp}
                    className="jc-card-elevated h-100 p-4"
                  >
                    <div className="jc-icon-tile">
                      <v.icon size={22} />
                    </div>
                    <h4 className="fw-bold mb-2" style={{ fontSize: "1.15rem" }}>
                      {v.title}
                    </h4>
                    <p className="text-secondary mb-0">{v.body}</p>
                  </motion.div>
                </Col>
              ))}
            </Row>
          </motion.div>
        </Container>
      </section>

      {/* Team */}
      <section
        className="jc-section-pad"
        style={{ background: "var(--jc-neutral-soft)" }}
      >
        <Container>
          <div className="text-center mb-5">
            <span className="jc-eyebrow">Team</span>
            <h2 className="jc-section-title">The people behind JobsConfirmed</h2>
            <p className="jc-section-subtitle">
              A small team of engineers and placement-cell veterans, focused on
              one problem.
            </p>
          </div>
          <Row className="g-4 justify-content-center">
            {TEAM.map((m, idx) => (
              <Col xs={12} sm={6} md={4} key={idx}>
                <div className="jc-card-elevated h-100 p-4 text-center">
                  <div
                    className="mx-auto mb-3 d-flex align-items-center justify-content-center"
                    style={{
                      width: 96,
                      height: 96,
                      borderRadius: "50%",
                      background: "var(--jc-neutral)",
                      color: "var(--jc-navy)",
                    }}
                    aria-hidden="true"
                  >
                    <FaUserCircle size={64} />
                  </div>
                  <h5 className="fw-bold mb-1">{m.name}</h5>
                  <div className="text-secondary small">{m.role}</div>
                </div>
              </Col>
            ))}
          </Row>
        </Container>
      </section>

      {/* CTA */}
      <section
        className="jc-section-pad text-white"
        style={{ background: "var(--jc-navy)" }}
      >
        <Container>
          <Row className="justify-content-center text-center">
            <Col xs={12} lg={9}>
              <h2
                className="fw-bold mb-3"
                style={{ fontSize: "clamp(1.75rem, 3.5vw, 2.5rem)" }}
              >
                Want to bring this to your campus?
              </h2>
              <p
                className="mb-4 mx-auto"
                style={{ maxWidth: 600, color: "rgba(255,255,255,0.78)" }}
              >
                Book a walkthrough or write to us. We'll respond within one
                business day.
              </p>
              <div className="d-flex flex-column flex-sm-row gap-3 justify-content-center">
                <Button href="/contact" className="jc-btn-primary px-4 py-2" size="lg">
                  Schedule a Demo
                </Button>
                <Button
                  href="mailto:hello@jobsconfirmed.com"
                  className="jc-btn-outline-light px-4 py-2"
                  size="lg"
                >
                  Email Us
                </Button>
              </div>
            </Col>
          </Row>
        </Container>
      </section>
    </>
  );
}
