import { useState } from "react";
import { Container, Row, Col, Alert } from "react-bootstrap";
import { apiFetch } from "../utils/APIFetcher";

export default function Contact() {
    const BACKEND_API_URL = import.meta.env.VITE_BACKEND_URI;
    const [formData, setFormData] = useState({
    name: "",
    email: "",
    phone: "",
    message: "",
  });
  const [status, setStatus] = useState({ type: "", message: "" });

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.id]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setStatus({ type: "", message: "" });

    try {
      const response = await apiFetch(`${BACKEND_API_URL}/api/contact-requests`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(formData),
      });

      if (response.ok) {
        setStatus({
          type: "success",
          message: "Thank you! Your message has been sent successfully. You will hear from us soon.",
        });
        setFormData({ name: "", email: "", phone: "", message: "" });
      } else {
        throw new Error("Failed to submit form");
      }
    } catch (error) {
      setStatus({
        type: "danger",
        message: "Something went wrong. Please try again later.",
      });
    }
  };
  return (
    <div style={{ backgroundColor: "#282E3F", padding: "30px" }}>
      <Container className="my-5">
        <h2 className="text-center text-white">Contact Us</h2>
        <Row className="g-4">
            <Col md={3}></Col>
          <Col md={6} className="p-4 rounded text-white text-center">
            <h4>Get in Touch</h4>
            <p>If you have any questions, feel free to reach out!</p>
            {status.message && (
        <Alert variant={status.type}>{status.message}</Alert>
      )}
            <form onSubmit={handleSubmit}  style={{ backgroundColor: "#EBECF2" }} className="p-4 rounded text-dark">
              <div className="mb-3">
                <label htmlFor="name" className="form-label">
                  Full Name
                </label>
                <input
                  type="text"
                  className="form-control"
                  id="name"
                  value={formData.name}
                  onChange={handleChange}
                  placeholder="Enter your name"
                  required
                />
              </div>

              <div className="mb-3">
                <label htmlFor="email" className="form-label">
                  Email Address
                </label>
                <input
                  type="email"
                  className="form-control"
                  id="email"
                  value={formData.email}
                  onChange={handleChange}
                  placeholder="Enter your email"
                  required
                />
              </div>

              <div className="mb-3">
                <label htmlFor="phone" className="form-label">
                  Contact Number
                </label>
                <input
                  type="tel"
                  className="form-control"
                  id="phone"
                  value={formData.phone}
                  onChange={handleChange}
                  placeholder="Enter your phone number"
                />
              </div>

              <div className="mb-3">
                <label htmlFor="message" className="form-label">
                  Your Question
                </label>
                <textarea
                  className="form-control"
                  id="message"
                  rows="4"
                  value={formData.message}
                  onChange={handleChange}
                  placeholder="Type your message here..."
                  required
                ></textarea>
              </div>

              <button type="submit" className="btn w-100" style={{ backgroundColor: "#282E3F", color: "#fff" }}>
                Send Message
              </button>
            </form>
          </Col>
            <Col md={3}></Col>
        </Row>
      </Container>
    </div>
  );
}
