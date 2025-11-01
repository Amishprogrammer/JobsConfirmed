import { Container, Row, Col, Button } from "react-bootstrap";
import {
  FaRocket,
  FaUsers,
  FaChartLine,
  FaNetworkWired,
  FaEye,
  FaTools,
  FaCheckCircle,
  FaEnvelope
} from "react-icons/fa";
import landingPageBackgroundImageForOverlay from "../assets/images/landingPageBackgroundImageForOverlay.png";
import whyChooseUsImage from "../assets/images/whyChooseUs.jpg";
import fastJobAccess from "../assets/images/fastJobAccess.jpg";
import referralSystem from "../assets/images/referralSystem.jpg";
import visibilityBoost from "../assets/images/visibilityBoost.jpg";
import studentDashboard from "../assets/images/studentDashboard.jpg";
import resumeReview from "../assets/images/resumeReview.jpg";
import platformIntegration from "../assets/images/platformIntegration.jpg";

export default function AboutUs() {
  return (
    <div style={{ backgroundColor: "#f8f9fa" }}>
      {/* Hero Section */}
      <section
        className="text-center text-white d-flex align-items-center justify-content-center"
        style={{
          backgroundImage: `url(${landingPageBackgroundImageForOverlay})`,
          backgroundSize: "cover",
          backgroundPosition: "center",
          minHeight: "60vh",
          position: "relative",
        }}
      >
        <div
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            backgroundColor: "rgba(40, 46, 63, 0.95)",
          }}
        ></div>
        <div style={{ position: "relative", zIndex: 2 }}>
          <h1 className="display-4 fw-bold">
            Empowering Careers, Connecting Futures
          </h1>
          <p className="lead">
            We connect students with top opportunities through data aggregation
            and powerful data-driven insights.
          </p>
        </div>
      </section>

      {/* About the Product */}
      <section className="py-5" style={{ backgroundColor: "#EBECF2" }}>
        <Container>
          <Row className="justify-content-center text-center">
            <Col md={8}>
              <h2 className="fw-bold mb-3">About Our Product</h2>
              <p className="text-muted">
                Our platform aggregates job openings from multiple sources,
                helping colleges manage placements efficiently. With our
                advanced analytics, students can find relevant opportunities
                faster, and administrators can track progress with ease.
              </p>
            </Col>
          </Row>
        </Container>
      </section>
      <section className="py-5" style={{ backgroundColor: "#EBECF2" }}>
        <Container>
          <h2 className="text-center fw-bold mb-5">What We Offer</h2>

          {/* 1 */}
          <Row className="align-items-center mb-5">
            <Col md={6}>
              <div style={{ textAlign: "center" }}>
                <FaRocket size={50} className="text-primary mb-3" />
              </div>
              <h4 style={{ textAlign: "center" }}>
                Fastest Access to Job Openings
              </h4>
              <p>
                As soon as a recruiter posts an opening, our system makes it
                instantly available to eligible students. This ensures real-time
                job availability and maximizes placement opportunities by
                reducing delays and disconnects between recruiters and
                applicants.
              </p>
            </Col>
            <Col md={1}></Col>
            <Col md={4}>
              <img
                src={fastJobAccess}
                alt="Fast Job Access"
                className="img-fluid rounded shadow"
              />
            </Col>
            <Col md={1}></Col>
          </Row>

          {/* 2 */}
          <Row className="align-items-center mb-5 flex-md-row-reverse">
            <Col md={6}>
              <div style={{ textAlign: "center" }}>
                <FaNetworkWired size={50} className="text-primary mb-3" />
              </div>
              <h4 style={{ textAlign: "center" }}>
                Referral & Networking System
              </h4>
              <p>
                We’ve built a referral ecosystem that integrates with
                professional networks, helping students:
              </p>
              <ul>
                <li>Connect with company employees and alumni</li>
                <li>Leverage personal networks for referrals</li>
                <li>Improve recruitment chances through smart engagement</li>
              </ul>
              <p>
                This social-first model mirrors real-world hiring patterns and
                significantly increases placement success rates.
              </p>
            </Col>
            <Col md={1}></Col>
            <Col md={4}>
              <img
                src={referralSystem}
                alt="Referral System"
                className="img-fluid rounded shadow"
              />
            </Col>
            <Col md={1}></Col>
          </Row>

          {/* 3 */}
          <Row className="align-items-center mb-5">
            <Col md={6}>
              <div style={{ textAlign: "center" }}>
                <FaEye size={50} className="text-primary mb-3" />
              </div>
              <h4 style={{ textAlign: "center" }}>
                Boosted Visibility for Students & Institutions
              </h4>
              <p>
                We boost student and institutional profiles across industries to
                improve:
              </p>
              <ul>
                <li>Visibility among hiring managers</li>
                <li>Chances of attracting better opportunities</li>
                <li>Institutional branding in the hiring ecosystem</li>
              </ul>
              <p>
                We’re committed to bridging the gap between students and the
                corporate world, helping the next generation of talent shine.
              </p>
            </Col>
            <Col md={1}></Col>
            <Col md={4}>
              <img
                src={visibilityBoost}
                alt="Visibility Boost"
                className="img-fluid rounded shadow"
              />
            </Col>
            <Col md={1}></Col>
          </Row>

          {/* 4 */}
          <Row className="align-items-center mb-5 flex-md-row-reverse">
            <Col md={6}>
              <div style={{ textAlign: "center" }}>
                <FaChartLine size={50} className="text-primary mb-3" />
              </div>
              <h4 style={{ textAlign: "center" }}>
                Student Management Dashboard for Colleges
              </h4>
              <p>A powerful portal for institutions offering:</p>
              <ul>
                <li>Day-to-day tracking of student engagement</li>
                <li>Placement activity insights</li>
                <li>Real-time data on submissions and applications</li>
              </ul>
              <p>
                Empowering placement teams with data-driven decisions and
                historical analytics for complete transparency.
              </p>
            </Col>
            <Col md={1}></Col>
            <Col md={4}>
              <img
                src={studentDashboard}
                alt="Student Management Dashboard"
                className="img-fluid rounded shadow"
              />
            </Col>
            <Col md={1}></Col>
          </Row>

          {/* 5 */}
          <Row className="align-items-center mb-5">
            <Col md={6}>
              <div style={{ textAlign: "center" }}>
                <FaTools size={50} className="text-primary mb-3" />
              </div>
              <h4 style={{ textAlign: "center" }}>
                Resume Upload & Review Tool
              </h4>
              <p>
                Students can upload resumes directly on the portal, allowing
                placement teams to:
              </p>
              <ul>
                <li>Review submissions efficiently</li>
                <li>Suggest improvements</li>
                <li>Track student readiness before drives</li>
              </ul>
              <p>
                This leads to stronger resume presentation and higher match
                rates.
              </p>
            </Col>
            <Col md={1}></Col>
            <Col md={4}>
              <img
                src={resumeReview}
                alt="Resume Review"
                className="img-fluid rounded shadow"
              />
            </Col>
            <Col md={1}></Col>
          </Row>

          {/* 6 */}
          <Row className="align-items-center flex-md-row-reverse">
            <Col md={6}>
              <div style={{ textAlign: "center" }}>
                <FaUsers size={50} className="text-primary mb-3" />
              </div>
              <h4 style={{ textAlign: "center" }}>
                Platform Integration with Top Hiring Channels
              </h4>
              <p>
                We bring the best of LinkedIn, InstaHire, and Indeed into one
                powerful platform — combining job listings, networking, and
                profile boosting. With growing partnerships, we’re constantly
                expanding opportunities for your students.
              </p>
            </Col>
            <Col md={1}></Col>
            <Col md={4}>
              <img
                src={platformIntegration}
                alt="Platform Integration"
                className="img-fluid rounded shadow"
              />
            </Col>
            <Col md={1}></Col>
          </Row>
        </Container>
      </section>

      {/* Why Choose Us */}
      <section className="py-5">
        <Container className="p-5">
          <Row className="align-items-center">
            <Col md={1}></Col>
            <Col md={4}>
              <img
                src={whyChooseUsImage}
                alt="Why Choose Us"
                className="img-fluid rounded shadow mb-4"
              />
            </Col>
            <Col md={1}></Col>
            <Col md={6}>
              <h2 className="fw-bold mb-4">Why Choose Us</h2>
              <ul className="list-unstyled">
                <li className="mb-3">
                  <FaCheckCircle className="text-success me-2" /> Tailored for
                  colleges and universities
                </li>
                <li className="mb-3">
                  <FaCheckCircle className="text-success me-2" /> Real-time job
                  aggregation and updates
                </li>
                <li className="mb-3">
                  <FaCheckCircle className="text-success me-2" /> Seamless
                  integration and support
                </li>
                <li className="mb-3">
                  <FaCheckCircle className="text-success me-2" /> Institutional
                  performance dashboards
                </li>
                <li className="mb-3">
                  <FaCheckCircle className="text-success me-2" /> Enhanced
                  placement efficiency
                </li>
                <li className="mb-3">
                  <FaCheckCircle className="text-success me-2" /> Data-driven
                  student monitoring
                </li>
                <li className="mb-3">
                  <FaCheckCircle className="text-success me-2" /> Custom support
                  for colleges & placement cells
                </li>
              </ul>
            </Col>
          </Row>
        </Container>
      </section>

      {/* Call to Action */}
      <section
        className="text-center text-white py-5"
        style={{ backgroundColor: "#282E3F" }}
      >
        <Container>
          <h3 className="fw-bold mb-3">
            Ready to Transform Your Placement Process?
          </h3>
          <p className="mb-4">
            Let’s work together to make your students career-ready.
          </p>
          {/* <Button variant="light" size="lg" href="/contact">
            Contact Us
          </Button> */}
          <p>For any inquiries, please reach out to us by clicking on the below email address.</p>
          <a
            href={`https://mail.google.com/mail/?view=cm&to=contact.jobsconfirmed@gmail.com&su=Support%20Request&body=Hi%20Team,%0A%0AWe%20would%20like%20to%20connect%20to%20explore%20the%20product.%0A%0AThank%20you.`}
            target="_blank"
            rel="noopener noreferrer"
            className="text-decoration-none text-white"
          >
            contact.jobsconfirmed@gmail.com
          </a>
        </Container>
      </section>
    </div>
  );
}
