import { Container, Row, Col } from "react-bootstrap";
import { FaLinkedin, FaGithub, FaEnvelope, FaWhatsapp } from "react-icons/fa";
import logo from "../assets/logo/logo.png";

export default function Footer() {
  return (
<footer className="d-flex w-100 text-white mt-auto py-4" style={{ backgroundColor: '#282E3F' }}>
  <Container fluid className="d-flex justify-content-center">
    <div className="d-flex align-items-center gap-3">
      <img
        src={logo}
        alt="MyLogo"
        height="50"
        className="d-inline-block align-top"
      />
      <span className="text-white small mb-0">
        &copy; {new Date().getFullYear()} JobsConfirmed. All rights reserved.
      </span>
    </div>
  </Container>
</footer>

  );
}
