import React from "react";
import { Navbar, Nav } from "react-bootstrap";

export default function Header() {
  return (
    <Navbar bg="light" expand="lg" className="shadow-sm px-3">
      <Navbar.Brand href="#">MyLogo</Navbar.Brand>
      <Navbar.Toggle aria-controls="basic-navbar-nav" />
      <Navbar.Collapse id="basic-navbar-nav">
        <Nav className="ms-auto">
          <Nav.Link href="#">Routes will go here</Nav.Link>
        </Nav>
      </Navbar.Collapse>
    </Navbar>
  );
}
