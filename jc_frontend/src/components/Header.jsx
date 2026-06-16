import { useEffect, useState } from "react";
import { Navbar, Nav, Container, Button } from "react-bootstrap";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import logo from "../assets/logo/logo.png";

export default function Header() {
  const location = useLocation();
  const navigate = useNavigate();
  const [expanded, setExpanded] = useState(false);

  // Close the mobile menu on route change
  useEffect(() => {
    setExpanded(false);
  }, [location.pathname]);

  const handleAnchorNav = (e, hash) => {
    e.preventDefault();
    setExpanded(false);
    if (location.pathname !== "/") {
      navigate(`/${hash}`);
      return;
    }
    const id = hash.replace("#", "");
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  return (
    <Navbar
      expand="lg"
      expanded={expanded}
      onToggle={setExpanded}
      fixed="top"
      variant="dark"
      className="jc-navbar py-2"
    >
      <Container>
        <Navbar.Brand
          as={NavLink}
          to="/"
          className="d-flex align-items-center gap-2 text-white"
        >
          <img
            src={logo}
            alt="JobsConfirmed logo"
            height="40"
            width="40"
            style={{ objectFit: "contain" }}
          />
          <span className="fw-bold" style={{ letterSpacing: "-0.01em" }}>
            JobsConfirmed
          </span>
        </Navbar.Brand>

        <Navbar.Toggle
          aria-controls="jc-main-nav"
          aria-label="Toggle navigation"
        />

        <Navbar.Collapse id="jc-main-nav">
          <Nav className="ms-auto align-items-lg-center">
            <Nav.Link as={NavLink} to="/" end>
              Home
            </Nav.Link>
            <Nav.Link as={NavLink} to="/about">
              About
            </Nav.Link>
            <Nav.Link
              href="/#pricing"
              onClick={(e) => handleAnchorNav(e, "#pricing")}
            >
              Pricing
            </Nav.Link>
            <Nav.Link as={NavLink} to="/contact">
              Contact
            </Nav.Link>
            <Button
              as={NavLink}
              to="/login"
              className="jc-btn-primary ms-lg-3 mt-2 mt-lg-0"
              size="sm"
            >
              Login
            </Button>
          </Nav>
        </Navbar.Collapse>
      </Container>
    </Navbar>
  );
}
