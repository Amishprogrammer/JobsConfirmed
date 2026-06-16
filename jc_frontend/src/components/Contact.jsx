import { useState } from "react";
import { Container, Row, Col, Button, Form } from "react-bootstrap";
import {
  FaEnvelope,
  FaPhone,
  FaMapMarkerAlt,
  FaClock,
} from "react-icons/fa";
import { apiFetch } from "../utils/APIFetcher";
import { useToast } from "./common/useToast";

const INITIAL_FORM = {
  name: "",
  college: "",
  email: "",
  phone: "",
  message: "",
  // Honeypot — must remain empty
  website: "",
};

export default function Contact() {
  const BACKEND_API_URL = import.meta.env.VITE_BACKEND_URI;
  const toast = useToast();

  const [formData, setFormData] = useState(INITIAL_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState({});

  const handleChange = (e) => {
    const { id, value } = e.target;
    setFormData((prev) => ({ ...prev, [id]: value }));
    if (errors[id]) {
      setErrors((prev) => ({ ...prev, [id]: undefined }));
    }
  };

  const validate = () => {
    const next = {};
    if (!formData.name.trim()) next.name = "Please enter your name.";
    if (!formData.college.trim()) next.college = "Please enter your college.";
    if (!formData.email.trim()) {
      next.email = "Please enter your email.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      next.email = "Please enter a valid email.";
    }
    if (!formData.phone.trim()) {
      next.phone = "Please enter your phone number.";
    } else if (!/^[+\d][\d\s\-()]{6,}$/.test(formData.phone)) {
      next.phone = "Please enter a valid phone number.";
    }
    if (!formData.message.trim()) next.message = "Please add a message.";
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (submitting) return;

    // Honeypot — silently drop bots without alerting them.
    if (formData.website) {
      setFormData(INITIAL_FORM);
      return;
    }

    if (!validate()) return;

    setSubmitting(true);
    try {
      const payload = {
        name: formData.name.trim(),
        email: formData.email.trim(),
        phone: formData.phone.trim(),
        message: `College: ${formData.college.trim()}\n\n${formData.message.trim()}`,
      };

      const response = await apiFetch(
        `${BACKEND_API_URL}/api/contact-requests`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }
      );

      if (response && response.ok) {
        toast.show(
          "Thanks — your message is in. We'll reply within one business day.",
          "success"
        );
        setFormData(INITIAL_FORM);
      } else {
        throw new Error("Submission failed");
      }
    } catch {
      toast.show(
        "Something went wrong. Please try again or email hello@jobsconfirmed.com.",
        "danger"
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      {/* Hero band */}
      <section
        className="text-white"
        style={{
          background: "var(--jc-navy)",
          paddingTop: "calc(64px + 3rem)",
          paddingBottom: "3rem",
        }}
      >
        <Container className="py-4">
          <div className="text-center">
            <span
              className="jc-eyebrow"
              style={{ color: "var(--jc-accent)" }}
            >
              Contact
            </span>
            <h1
              className="fw-bold mb-2"
              style={{ fontSize: "clamp(1.75rem, 4vw, 2.75rem)" }}
            >
              Let's talk about your placement cell
            </h1>
            <p
              className="mb-0 mx-auto"
              style={{
                maxWidth: 640,
                color: "rgba(255,255,255,0.8)",
              }}
            >
              Tell us a bit about your team and we'll reach out within one
              business day with a tailored demo.
            </p>
          </div>
        </Container>
      </section>

      <section
        className="jc-section-pad"
        style={{ background: "var(--jc-neutral-soft)" }}
      >
        <Container>
          <Row className="g-4">
            <Col xs={12} lg={5}>
              <div className="h-100 d-flex flex-column gap-4">
                <div>
                  <h3 className="fw-bold mb-3">Reach out directly</h3>
                  <p className="text-secondary">
                    Prefer email or phone? We respond to both within one
                    business day.
                  </p>
                </div>
                <ContactRow
                  icon={FaEnvelope}
                  label="Email"
                  value="hello@jobsconfirmed.com"
                  href="mailto:hello@jobsconfirmed.com"
                />
                <ContactRow
                  icon={FaPhone}
                  label="Phone"
                  value="+91 83493 12393"
                  href="tel:+918349312393"
                />
                <ContactRow
                  icon={FaMapMarkerAlt}
                  label="Office"
                  value="Bengaluru, Karnataka, India"
                />
                <ContactRow
                  icon={FaClock}
                  label="Hours"
                  value="Mon – Fri, 10:00 to 18:00 IST"
                />
              </div>
            </Col>
            <Col xs={12} lg={7}>
              <Form onSubmit={handleSubmit} noValidate className="jc-form-card">
                {/* Honeypot — hidden from real users */}
                <div className="jc-honeypot" aria-hidden="true">
                  <label htmlFor="website">Website</label>
                  <input
                    type="text"
                    id="website"
                    name="website"
                    autoComplete="off"
                    tabIndex={-1}
                    value={formData.website}
                    onChange={handleChange}
                  />
                </div>

                <Row className="g-3">
                  <Col xs={12} md={6}>
                    <Form.Group controlId="name">
                      <Form.Label>Full name</Form.Label>
                      <Form.Control
                        type="text"
                        value={formData.name}
                        onChange={handleChange}
                        placeholder="Rahul Sharma"
                        isInvalid={!!errors.name}
                        required
                      />
                      <Form.Control.Feedback type="invalid">
                        {errors.name}
                      </Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                  <Col xs={12} md={6}>
                    <Form.Group controlId="college">
                      <Form.Label>College / Institute</Form.Label>
                      <Form.Control
                        type="text"
                        value={formData.college}
                        onChange={handleChange}
                        placeholder="IIT / NIT / BITS / ..."
                        isInvalid={!!errors.college}
                        required
                      />
                      <Form.Control.Feedback type="invalid">
                        {errors.college}
                      </Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                  <Col xs={12} md={6}>
                    <Form.Group controlId="email">
                      <Form.Label>Work email</Form.Label>
                      <Form.Control
                        type="email"
                        value={formData.email}
                        onChange={handleChange}
                        placeholder="you@college.edu.in"
                        isInvalid={!!errors.email}
                        required
                      />
                      <Form.Control.Feedback type="invalid">
                        {errors.email}
                      </Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                  <Col xs={12} md={6}>
                    <Form.Group controlId="phone">
                      <Form.Label>Phone</Form.Label>
                      <Form.Control
                        type="tel"
                        value={formData.phone}
                        onChange={handleChange}
                        placeholder="+91 98765 43210"
                        isInvalid={!!errors.phone}
                        required
                      />
                      <Form.Control.Feedback type="invalid">
                        {errors.phone}
                      </Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                  <Col xs={12}>
                    <Form.Group controlId="message">
                      <Form.Label>What can we help with?</Form.Label>
                      <Form.Control
                        as="textarea"
                        rows={5}
                        value={formData.message}
                        onChange={handleChange}
                        placeholder="Tell us about your placement cell, batch size, and what you're trying to improve."
                        isInvalid={!!errors.message}
                        required
                      />
                      <Form.Control.Feedback type="invalid">
                        {errors.message}
                      </Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                  <Col xs={12} className="mt-4">
                    <Button
                      type="submit"
                      className="jc-btn-primary w-100 w-md-auto px-4"
                      disabled={submitting}
                    >
                      {submitting ? "Sending…" : "Send message"}
                    </Button>
                    <p className="text-secondary small mt-3 mb-0">
                      By submitting, you agree to be contacted about
                      JobsConfirmed. We never share your information.
                    </p>
                  </Col>
                </Row>
              </Form>
            </Col>
          </Row>
        </Container>
      </section>
    </>
  );
}

// eslint-disable-next-line no-unused-vars
function ContactRow({ icon: Icon, label, value, href }) {
  const inner = (
    <div className="d-flex align-items-start gap-3">
      <div
        className="jc-icon-tile"
        style={{ width: 44, height: 44, marginBottom: 0, flexShrink: 0 }}
      >
        <Icon size={18} />
      </div>
      <div>
        <div className="small text-secondary text-uppercase fw-bold" style={{ letterSpacing: "0.08em" }}>
          {label}
        </div>
        <div className="fw-semibold" style={{ color: "var(--jc-text)" }}>
          {value}
        </div>
      </div>
    </div>
  );
  if (href) {
    return (
      <a
        href={href}
        className="text-decoration-none"
        style={{ color: "inherit" }}
      >
        {inner}
      </a>
    );
  }
  return inner;
}
