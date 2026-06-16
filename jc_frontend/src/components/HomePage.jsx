import React, { lazy, Suspense } from "react";
import { Container, Row, Col, Button } from "react-bootstrap";
// eslint-disable-next-line no-unused-vars
import { motion } from "framer-motion";
import {
  FaClock,
  FaUserSlash,
  FaSearchDollar,
  FaArrowRight,
  FaChevronRight,
  FaChevronDown,
  FaFilter,
  FaUsers,
  FaPaperPlane,
  FaShieldAlt,
  FaUserShield,
  FaBell,
  FaLayerGroup,
  FaEnvelope,
  FaPhone,
} from "react-icons/fa";
import landingPageBackgroundImageForOverlay from "../assets/images/landingPageBackgroundImageForOverlay.png";

const Typewriter = lazy(() => import("./TypeWriter"));
const PricingCards = lazy(() => import("./PricingCards"));

const fadeInUp = {
  hidden: { opacity: 0, y: 24 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.5, ease: "easeOut" } },
};

const scrollToId = (id) => {
  const el = document.getElementById(id);
  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
};

/* ----------------------------- Small components ---------------------------- */

function SectionHeading({ eyebrow, title, subtitle, light = false }) {
  return (
    <div className="text-center mb-5">
      {eyebrow ? (
        <span
          className="jc-eyebrow"
          style={light ? { color: "var(--jc-accent)" } : undefined}
        >
          {eyebrow}
        </span>
      ) : null}
      <h2
        className="jc-section-title"
        style={light ? { color: "#fff" } : undefined}
      >
        {title}
      </h2>
      {subtitle ? (
        <p
          className="jc-section-subtitle"
          style={light ? { color: "rgba(255,255,255,0.78)" } : undefined}
        >
          {subtitle}
        </p>
      ) : null}
    </div>
  );
}

// eslint-disable-next-line no-unused-vars
function FeatureCard({ icon: Icon, title, body }) {
  return (
    <motion.div
      variants={fadeInUp}
      className="jc-card-elevated h-100 p-4 d-flex flex-column"
    >
      <div className="jc-icon-tile">
        <Icon size={22} />
      </div>
      <h4 className="fw-bold mb-2" style={{ fontSize: "1.15rem" }}>
        {title}
      </h4>
      <p className="text-secondary mb-0">{body}</p>
    </motion.div>
  );
}

function MetricCard({ value, label, note }) {
  return (
    <motion.div
      variants={fadeInUp}
      className="text-center px-3"
    >
      <div className="jc-stat-num">{value}</div>
      <div className="fw-semibold mb-1" style={{ color: "#fff" }}>
        {label}
      </div>
      {note ? (
        <div className="small" style={{ color: "rgba(255,255,255,0.6)" }}>
          {note}
        </div>
      ) : null}
    </motion.div>
  );
}

// eslint-disable-next-line no-unused-vars
function StepCard({ number, icon: Icon, title, body, isLast }) {
  return (
    <Col xs={12} md={3} className="d-flex flex-md-row align-items-stretch">
      <motion.div
        variants={fadeInUp}
        className="jc-card-elevated p-4 h-100 w-100 d-flex flex-column"
      >
        <span className="jc-step-num">{number}</span>
        <div
          className="mb-3"
          style={{ color: "var(--jc-navy)" }}
          aria-hidden="true"
        >
          <Icon size={28} />
        </div>
        <h5 className="fw-bold mb-2" style={{ fontSize: "1.05rem" }}>
          {title}
        </h5>
        <p className="text-secondary mb-0 small">{body}</p>
      </motion.div>
      {!isLast ? (
        <>
          <div
            className="d-none d-md-flex align-items-center justify-content-center jc-step-arrow"
            style={{ width: 24 }}
            aria-hidden="true"
          >
            <FaChevronRight />
          </div>
          <div
            className="d-flex d-md-none justify-content-center w-100 my-2 jc-step-arrow"
            aria-hidden="true"
          >
            <FaChevronDown />
          </div>
        </>
      ) : null}
    </Col>
  );
}

const PROBLEMS = [
  {
    icon: FaClock,
    title: "Manual outreach burns 3–5 days a week",
    body: "Placement officers waste hours combing job boards, copying leads into spreadsheets, and sending one-off emails.",
  },
  {
    icon: FaUserSlash,
    title: "Cold applications rarely convert",
    body: "Without a referrer inside the company, student resumes stall in ATS queues that recruiters never read.",
  },
  {
    icon: FaSearchDollar,
    title: "Naukri & LinkedIn Premium don't aggregate referrals",
    body: "You pay for listings, but nothing maps openings to the alumni or contacts who can actually push the resume through.",
  },
];

const STEPS = [
  {
    icon: FaLayerGroup,
    title: "Aggregate",
    body: "Continuously pulls openings from LinkedIn, Naukri, Indeed, InstaHire, and direct careers pages.",
  },
  {
    icon: FaFilter,
    title: "Match",
    body: "Filters jobs to the keywords, branches, and eligibility rules each batch needs.",
  },
  {
    icon: FaUsers,
    title: "Discover referrers",
    body: "Identifies alumni and employees at the hiring company who can refer your students.",
  },
  {
    icon: FaPaperPlane,
    title: "Auto-outreach",
    body: "Sends personalized referral asks at scale, with audit logs and limits per account.",
  },
];

const FEATURES = [
  {
    icon: FaLayerGroup,
    title: "Cross-platform job aggregation",
    body: "One feed of relevant openings across major job boards and company sites — deduplicated and ranked.",
  },
  {
    icon: FaBell,
    title: "Personalized job alerts",
    body: "Students see only roles that match their skill, branch, and eligibility — by email and in-app.",
  },
  {
    icon: FaUsers,
    title: "Referral discovery",
    body: "Surface alumni and target-company contacts for every open role automatically.",
  },
  {
    icon: FaPaperPlane,
    title: "Automated referral outreach",
    body: "Send templated, personalized referral messages with per-account rate limits and tracking.",
  },
  {
    icon: FaUserShield,
    title: "Team management with RBAC",
    body: "Roles for placement leads, coordinators, and faculty — with permissions and approvals.",
  },
  {
    icon: FaShieldAlt,
    title: "Compliance-ready audit trail",
    body: "Every message, approval, and access event is logged — ready for institutional review.",
  },
];

const METRICS = [
  { value: "10×", label: "outreach throughput", note: "vs. manual workflow" },
  { value: "60%", label: "less placement-cell workload", note: "team time reclaimed" },
  { value: "3×", label: "referral conversion", note: "vs. cold apply" },
];

const TRUST_COLLEGES = ["IIT-tier", "NIT-tier", "BITS / IIIT", "State Tech"];

/* ---------------------------------- Page ---------------------------------- */

export default function HomePage() {
  return (
    <>
      {/* HERO */}
      <section
        className="position-relative text-white"
        style={{
          backgroundImage: `linear-gradient(rgba(40,46,63,0.78), rgba(40,46,63,0.92)), url(${landingPageBackgroundImageForOverlay})`,
          backgroundSize: "cover",
          backgroundPosition: "center",
          minHeight: "min(92vh, 760px)",
          paddingTop: "calc(64px + 4rem)",
          paddingBottom: "4rem",
        }}
      >
        <Container className="position-relative" style={{ zIndex: 2 }}>
          <Row className="justify-content-center text-center">
            <Col xs={12} lg={10} xl={9}>
              <motion.div
                initial="hidden"
                animate="visible"
                variants={fadeInUp}
              >
                <span
                  className="jc-eyebrow"
                  style={{ color: "var(--jc-accent)" }}
                >
                  Placement-cell platform
                </span>
                <h1
                  className="fw-bold mb-3"
                  style={{
                    fontSize: "clamp(2rem, 5vw, 3.75rem)",
                    lineHeight: 1.1,
                  }}
                >
                  Find the job. Find the person inside.{" "}
                  <span style={{ color: "var(--jc-accent)" }}>
                    Ask for the referral.
                  </span>{" "}
                  <span className="d-inline-block">— Automatically.</span>
                </h1>
                <p
                  className="mx-auto mb-4"
                  style={{
                    fontSize: "1.15rem",
                    maxWidth: 720,
                    color: "rgba(255,255,255,0.85)",
                  }}
                >
                  JobsConfirmed turns scattered job listings into qualified
                  referral pipelines — built for placement cells of India's
                  top engineering colleges.
                </p>
                <Suspense fallback={<div style={{ minHeight: 50 }} />}>
                  <Typewriter text={"Aggregate. Match. Refer. Place."} />
                </Suspense>
                <div className="d-flex flex-column flex-sm-row gap-3 justify-content-center mt-4">
                  <Button
                    href="/contact"
                    className="jc-btn-primary px-4 py-2"
                    size="lg"
                  >
                    Schedule a Demo
                  </Button>
                  <Button
                    href="/login"
                    className="jc-btn-outline-light px-4 py-2"
                    size="lg"
                  >
                    Login
                  </Button>
                </div>
              </motion.div>
            </Col>
          </Row>
        </Container>

        <button
          type="button"
          onClick={() => scrollToId("trust-strip")}
          aria-label="Scroll to next section"
          className="position-absolute start-50 translate-middle-x"
          style={{
            bottom: 24,
            background: "transparent",
            border: "1.5px solid rgba(255,255,255,0.6)",
            color: "#fff",
            borderRadius: 999,
            width: 44,
            height: 44,
            display: "inline-flex",
            alignItems: "center",
            justifyContent: "center",
            cursor: "pointer",
            zIndex: 2,
          }}
        >
          <FaChevronDown />
        </button>
      </section>

      {/* TRUST STRIP */}
      <section
        id="trust-strip"
        className="py-4"
        style={{ background: "var(--jc-neutral)" }}
      >
        <Container>
          <Row className="align-items-center g-3">
            <Col xs={12} md={4}>
              <p
                className="mb-0 text-center text-md-start fw-semibold"
                style={{ color: "var(--jc-text-muted)" }}
              >
                Built for placement cells of India's top engineering colleges
              </p>
            </Col>
            <Col xs={12} md={8}>
              <Row className="g-2">
                {TRUST_COLLEGES.map((c) => (
                  <Col xs={6} sm={3} key={c}>
                    <div className="jc-logo-tile">{c}</div>
                  </Col>
                ))}
              </Row>
            </Col>
          </Row>
        </Container>
      </section>

      {/* PROBLEM */}
      <section className="jc-section-pad" style={{ background: "#fff" }}>
        <Container>
          <SectionHeading
            eyebrow="The problem"
            title="Placement cells weren't built for the modern referral economy"
            subtitle="Without an inside-the-company referrer, even strong resumes get lost."
          />
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, amount: 0.2 }}
            transition={{ staggerChildren: 0.1 }}
          >
            <Row className="g-4">
              {PROBLEMS.map((p) => (
                <Col xs={12} md={4} key={p.title}>
                  <FeatureCard {...p} />
                </Col>
              ))}
            </Row>
          </motion.div>
        </Container>
      </section>

      {/* HOW IT WORKS */}
      <section
        id="how-it-works"
        className="jc-section-pad"
        style={{ background: "var(--jc-neutral-soft)" }}
      >
        <Container>
          <SectionHeading
            eyebrow="How it works"
            title="A four-step pipeline from listing to referral"
            subtitle="Set the rules once. JobsConfirmed runs the loop, then hands curated leads to your team."
          />
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, amount: 0.15 }}
            transition={{ staggerChildren: 0.1 }}
          >
            <Row className="g-3 align-items-stretch">
              {STEPS.map((s, i) => (
                <StepCard
                  key={s.title}
                  number={i + 1}
                  icon={s.icon}
                  title={s.title}
                  body={s.body}
                  isLast={i === STEPS.length - 1}
                />
              ))}
            </Row>
          </motion.div>
        </Container>
      </section>

      {/* FEATURES */}
      <section id="features" className="jc-section-pad" style={{ background: "#fff" }}>
        <Container>
          <SectionHeading
            eyebrow="Features"
            title="Built for institutional teams"
            subtitle="Designed with placement officers — not as a generic job board, but as a workflow tool."
          />
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, amount: 0.15 }}
            transition={{ staggerChildren: 0.08 }}
          >
            <Row className="g-4">
              {FEATURES.map((f) => (
                <Col xs={12} sm={6} lg={4} key={f.title}>
                  <FeatureCard {...f} />
                </Col>
              ))}
            </Row>
          </motion.div>
        </Container>
      </section>

      {/* METRICS */}
      <section
        id="outcomes"
        className="jc-section-pad"
        style={{ background: "var(--jc-navy)" }}
      >
        <Container>
          <SectionHeading
            eyebrow="Outcomes"
            title="What placement cells unlock"
            subtitle="Illustrative ranges from pilot deployments; numbers vary by institute size and adoption."
            light
          />
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, amount: 0.2 }}
            transition={{ staggerChildren: 0.12 }}
          >
            <Row className="g-4 align-items-center">
              {METRICS.map((m) => (
                <Col xs={12} md={4} key={m.label}>
                  <MetricCard {...m} />
                </Col>
              ))}
            </Row>
          </motion.div>
          <p
            className="text-center small mt-4 mb-0"
            style={{ color: "rgba(255,255,255,0.55)" }}
          >
            * Figures are illustrative. Contact us for institute-specific baselines.
          </p>
        </Container>
      </section>

      {/* PRICING */}
      <Suspense
        fallback={
          <div
            className="d-flex justify-content-center align-items-center py-5"
            style={{ minHeight: 320, background: "var(--jc-neutral-soft)" }}
          >
            <div className="spinner-border" role="status" aria-label="Loading pricing" />
          </div>
        }
      >
        <PricingCards />
      </Suspense>

      {/* FINAL CTA */}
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
                Ready to upgrade your placement cell?
              </h2>
              <p
                className="mb-4 mx-auto"
                style={{
                  maxWidth: 620,
                  color: "rgba(255,255,255,0.78)",
                  fontSize: "1.05rem",
                }}
              >
                Book a 30-minute walkthrough. We'll show you the dashboards, the
                referral pipeline, and the audit trail — using sample data from
                a peer institute.
              </p>
              <div className="d-flex flex-column flex-sm-row gap-3 justify-content-center mb-4">
                <Button
                  href="/contact"
                  className="jc-btn-primary px-4 py-2"
                  size="lg"
                >
                  Schedule a Demo <FaArrowRight className="ms-2" size={14} />
                </Button>
                <Button
                  href="mailto:hello@jobsconfirmed.com"
                  className="jc-btn-outline-light px-4 py-2"
                  size="lg"
                >
                  Email Sales
                </Button>
              </div>
              <div className="d-flex flex-wrap gap-4 justify-content-center small">
                <a
                  href="mailto:hello@jobsconfirmed.com"
                  className="d-inline-flex align-items-center gap-2 text-white"
                  style={{ opacity: 0.9 }}
                >
                  <FaEnvelope /> hello@jobsconfirmed.com
                </a>
                <a
                  href="tel:+918349312393"
                  className="d-inline-flex align-items-center gap-2 text-white"
                  style={{ opacity: 0.9 }}
                >
                  <FaPhone /> +91 83493 12393
                </a>
              </div>
            </Col>
          </Row>
        </Container>
      </section>
    </>
  );
}
