import { Navbar, Nav } from "react-bootstrap";
import logo from "../assets/logo/logo.png";

export default function Header() {
  return (
    <div>
    <Navbar expand="lg" className="shadow-sm px-3 fixed-top" style={{ backgroundColor: '#282E3F' }}>
      <Navbar.Brand href={null} className="text-white">
        <img
          src={logo}
          alt="MyLogo"
          height="50"
          className="d-inline-block align-top"
        />
      </Navbar.Brand>
      {/* <Navbar.Toggle aria-controls="basic-navbar-nav" />
      <Navbar.Collapse id="basic-navbar-nav">
        <Nav className="ms-auto">
          <Nav.Link href="" className="text-white">
            Routes will go here
          </Nav.Link>
        </Nav>
      </Navbar.Collapse> */}
    </Navbar>
    <div style={{ height: "70px" }}></div>
    </div>
  );
}
