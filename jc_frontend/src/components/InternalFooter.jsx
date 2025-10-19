import { Container, Row, Col } from "react-bootstrap";
import { FaLinkedin, FaGithub, FaEnvelope, FaWhatsapp } from "react-icons/fa";
import logo from "../assets/logo/logo.png";

export default function Footer() {
  return (
    <footer
      className="d-flex w-100 text-white mt-auto py-4"
      style={{ backgroundColor: "#282E3F" }}
    >
      <Container className="d-flex flex-column flex-md-row justify-content-center align-items-center gap-2 ms-5">
        <img
          src={logo}
          alt="MyLogo"
          height="50"
          className="d-inline-block align-top"
        />
        <div className="text-white small mb-0 text-center text-md-start">
          &copy; {new Date().getFullYear()} JobsConfirmed. All rights reserved.
        </div>
      </Container>
    </footer>
  );
}
