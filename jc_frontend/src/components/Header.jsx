import { Navbar, Nav, Container } from "react-bootstrap";
import logo from "../assets/logo/logo.png";

export default function Header() {
  return (
    <>
      <Navbar
        expand="lg"
        className="shadow-sm fixed-top"
        style={{ backgroundColor: "#282E3F" }}
      >
        <Container>
          {/* Brand/logo on the left */}
          <Navbar.Brand
            href="/"
            className="text-white d-flex align-items-center"
          >
            <img
              src={logo}
              alt="MyLogo"
              height="50"
              className="d-inline-block align-top ms-4"
            />
            <span className="fw-bold">JobsConfirmed</span>
          </Navbar.Brand>

          {/* Navbar toggle for mobile */}
          <Navbar.Toggle
            aria-controls="basic-navbar-nav"
            className="border-white me-3"
          >
            <span
              className="navbar-toggler-icon"
              style={{ filter: "invert(1)" }}
            ></span>
          </Navbar.Toggle>

          {/* Links on the right */}
          <Navbar.Collapse id="basic-navbar-nav" className="me-4">
            <Nav className="ms-auto">
              {/* <Nav.Link href="/login" className="text-white ms-4">
                Login / Register
              </Nav.Link> */}
              <Nav.Link href="/about" className="text-white ms-4">
                About
              </Nav.Link>
              {/* <Nav.Link href="/contact" className="text-white ms-4">
                Contact
              </Nav.Link> */}
            </Nav>
          </Navbar.Collapse>
        </Container>
      </Navbar>

      {/* Horizontal line below navbar */}
      <div
        style={{
          marginTop: "70px",
          backgroundColor: "#282E3F",
          padding: "10px",
        }}
      >
        <Container>
          <div
            style={{ height: "2px", backgroundColor: "#ffffff", width: "100%" }}
          ></div>
        </Container>
      </div>
    </>
  );
}
