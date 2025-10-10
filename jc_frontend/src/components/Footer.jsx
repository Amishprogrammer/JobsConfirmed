import { Container, Row, Col } from "react-bootstrap";

export default function Footer() {
  return (
    <footer className="d-flex flex-wrap w-100 bg-dark text-white mt-auto py-4">
      <Container fluid>
        <Row>
          <Col md={4} style={{ paddingLeft: '80px' }}>
            <h5>About</h5>
            <p>Sample project footer. Add company info here.</p>
          </Col>
          <Col md={4} style={{ paddingLeft: '80px' }}>
            <h5>Quick Links</h5>
            <ul className="list-unstyled">
              <li>
                <a href="#" className="text-white text-decoration-none">
                  Home
                </a>
              </li>
              <li>
                <a href="#" className="text-white text-decoration-none">
                  About
                </a>
              </li>
            </ul>
          </Col>
          <Col md={4} style={{ paddingLeft: '80px' }}>
            <h5>References</h5>
            <ul className="list-unstyled">
              <li>
                <a href="#" className="text-white text-decoration-none">
                  Docs
                </a>
              </li>
              <li>
                <a href="#" className="text-white text-decoration-none">
                  GitHub
                </a>
              </li>
            </ul>
          </Col>
        </Row>
        <div className="text-center mt-3">
          &copy; {new Date().getFullYear()} JobsConfirmed
        </div>
      </Container>
    </footer>
  );
}
