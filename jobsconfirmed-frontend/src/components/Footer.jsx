import React from "react";
import { Container, Row, Col } from "react-bootstrap";

export default function Footer() {
  return (
    <footer className="bg-light text-dark mt-auto py-4">
      <Container>
        <Row>
          <Col md={4}>
            <h5>About</h5>
            <p>Sample project footer. Add company info here.</p>
          </Col>
          <Col md={4}>
            <h5>Quick Links</h5>
            <ul className="list-unstyled">
              <li><a href="#">Home</a></li>
              <li><a href="#">About</a></li>
            </ul>
          </Col>
          <Col md={4}>
            <h5>References</h5>
            <ul className="list-unstyled">
              <li><a href="#">Docs</a></li>
              <li><a href="#">GitHub</a></li>
            </ul>
          </Col>
        </Row>
        <div className="text-center mt-3">&copy; {new Date().getFullYear()} My Company</div>
      </Container>
    </footer>
  );
}
