import { Container, Row, Col } from "react-bootstrap";
import { FaLinkedin, FaGithub, FaEnvelope, FaWhatsapp } from "react-icons/fa";
import AmishSingh from "../assets/founder-images/AmishSingh.jpg";
import PavanJain from "../assets/founder-images/PavanJain.jpg";
import AdityaSharma from "../assets/founder-images/AdityaSharma.jpg";

const founders = [
  {
    name: "Amish Singh",
    role: "Data Engineer",
    image: AmishSingh,
    github: "https://github.com/Amishprogrammer",
    linkedin: "https://www.linkedin.com/in/amish-singh-18293923a/",
  },
  {
    name: "Pavan Jain",
    role: "Full Stack Developer",
    image: PavanJain,
    github: "https://github.com/Pavanjain1996",
    linkedin: "https://www.linkedin.com/in/pavan-jain-58378313b/",
  },
  {
    name: "Aditya Sharma",
    role: "Sales Executive",
    image: AdityaSharma,
    linkedin: "https://www.linkedin.com/in/aditya-sharma-5a023a187/",
  },
];

export default function Footer() {
  return (
    <footer className="d-flex flex-wrap w-100 text-white mt-auto py-4" style={{ backgroundColor: '#282E3F' }}>
      <Container fluid>
        <Row>
          <Col md={4} style={{ paddingLeft: "70px", paddingTop: "10px" }}>
            <h5>About Us</h5>
            <hr />
            <p>
              Our platform helps job seekers stay ahead of the crowd by
              aggregating opportunities from multiple job sources and sending
              instant alerts before application quotas are filled. <br /> <br />
              We also make the referral process seamless by connecting users
              with employees at their target companies, empowering them to
              secure referrals faster and improve their chances of landing the
              right job.
            </p>
            <p className="text-white small mb-0">
              &copy; {new Date().getFullYear()} JobsConfirmed. All rights
              reserved.
            </p>
          </Col>
          <Col md={4} style={{ paddingLeft: "70px", paddingTop: "10px" }}>
            <h5>Founding Members</h5>
            <hr />
            <div className="d-flex flex-column gap-3">
              {founders.map((founder, index) => (
                <div key={index} className="d-flex align-items-center">
                  <img
                    src={founder.image}
                    alt={founder.name}
                    className="rounded-circle me-3"
                    width="50"
                    height="50"
                  />
                  <div>
                    <strong>{founder.name}</strong>
                    <br />
                    <small className="text-white">{founder.role}</small>
                    <div className="d-flex gap-2 mt-1">
                      {founder.github && (
                        <a
                          href={founder.github}
                          target="_blank"
                          className="text-white"
                        >
                          <FaGithub />
                        </a>
                      )}
                      {founder.linkedin && (
                        <a
                          href={founder.linkedin}
                          target="_blank"
                          className="text-white"
                        >
                          <FaLinkedin />
                        </a>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </Col>
          <Col md={4} style={{ paddingLeft: "70px", paddingTop: "10px" }}>
            <h5>Help &amp; Support</h5>
            <hr />
            <ul className="list-unstyled">
              <li>
                <a
                  href={`https://mail.google.com/mail/?view=cm&to=help.jobsconfirmed@gmail.com&su=Support%20Request&body=Hi%20Team,%0A%0AI%20am%20facing%20an%20issue%20with%20the%20JobsConfirmed%20platform.%20Please%20assist%20me%20with%20resolving%20it.%0A%0AThank%20you.`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-decoration-none text-white"
                >
                  <div className="d-flex align-items-center">
                    <FaEnvelope className="me-2" />
                    <span>Drop us an Email</span>
                  </div>
                </a>
              </li>
              <li>
                <a
                  href={`https://wa.me/918349312393?text=Hi%20Team,%0A%0AI%20am%20facing%20an%20issue%20with%20the%20JobsConfirmed%20platform.%20Please%20assist%20me%20with%20resolving%20it.%0A%0AThank%20you.`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-decoration-none text-white"
                >
                  <div className="d-flex align-items-center">
                    <FaWhatsapp className="me-2" />
                    <span>DM us on WhatsApp</span>
                  </div>
                </a>
              </li>
            </ul>
          </Col>
        </Row>
      </Container>
    </footer>
  );
}
