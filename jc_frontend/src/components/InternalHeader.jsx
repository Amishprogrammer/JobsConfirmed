import { Navbar, Nav } from "react-bootstrap";
import logo from "../assets/logo/logo.png";

const token = localStorage.getItem("token");

export default function Header() {
  return (
    <div>
    <Navbar expand="lg" className="shadow-sm px-3 fixed-top" style={{ backgroundColor: '#282E3F' }}>
      <Navbar.Brand href= {token ? "/dashboard" : "/"} className="text-white">
        <img
          src={logo}
          alt="MyLogo"
          height="50"
          className="d-inline-block align-top"
        />
      </Navbar.Brand>
    </Navbar>
    <div style={{ height: "70px" }}></div>
    </div>
  );
}
