import React from "react";
import { Container, Row, Col, Card, Button } from "react-bootstrap";
import { FaCheck } from "react-icons/fa";

export default function PricingCards() {
  const plansOverStudents = [
    {
      title: "Bronze",
      price: "1.25 Lakh/Mo",
      features: [
        "Manage up to 1,000 students",
        "Track up to 25 keywords",
        "Analytics dashboard",
        "Specialized weekly and monthly reports",
      ],
      buttonText: "Get Started",
      borderColor: "rgb(205,127,50)",
    },
    {
      title: "Silver",
      price: "1.75 Lakh/Mo",
      features: [
        "Manage up to 1,500 students",
        "Track up to 25 keywords",
        "Analytics dashboard",
        "Specialized weekly and monthly reports",
      ],
      buttonText: "Get Started",
      borderColor: "rgb(192,192,192)",
    },
    {
      title: "Gold",
      price: "2.00 Lakh/Mo",
      features: [
        "Manage up to 2,000 students",
        "Track up to 25 keywords",
        "Analytics dashboard",
        "Specialized weekly and monthly reports",
      ],
      buttonText: "Get Started",
      borderColor: "rgb(255,215,0)",
    },
  ];

  const plansOverKeywords = [
    {
      title: "Bronze",
      price: "1.25 Lakh/Mo",
      features: [
        "Manage up to 1,000 students",
        "Track up to 25 keywords",
        "Analytics dashboard",
        "Specialized weekly and monthly reports",
      ],
      buttonText: "Get Started",
      borderColor: "rgb(205,127,50)",
    },
    {
      title: "Silver",
      price: "2.00 Lakh/Mo",
      features: [
        "Manage up to 1,000 students",
        "Track up to 50 keywords",
        "Analytics dashboard",
        "Specialized weekly and monthly reports",
      ],
      buttonText: "Get Started",
      borderColor: "rgb(192,192,192)",
    },
    {
      title: "Gold",
      price: "2.50 Lakh/Mo",
      features: [
        "Manage up to 1,000 students",
        "Track up to 75 keywords",
        "Analytics dashboard",
        "Specialized weekly and monthly reports",
      ],
      buttonText: "Get Started",
      borderColor: "rgb(255,215,0)",
    },
  ];

  return (
    <div style={{ backgroundColor: "#282E3F" }}>
      <Container className="px-5 py-5">
        <h2 className="text-center mb-4 text-white">
          Our Pricing Plans - Over #Students
        </h2>
        <Row className="g-4">
          {plansOverStudents.map((plan, idx) => (
            <Col key={idx} md={4}>
              <Card
                className="h-100 text-center p-3 text-white"
                style={{
                  border: "10px solid " + plan.borderColor, // solid border
                  borderRadius: "0px",
                  backgroundColor: "#282E3F",
                }}
              >
                <Card.Body>
                  <Card.Title className="mb-3">{plan.title}</Card.Title>
                  <Card.Subtitle className="mb-3 fs-3">
                    {plan.price}
                  </Card.Subtitle>
                  <ul className="list-unstyled mb-4">
                    {plan.features.map((feature, i) => (
                      <li key={i}><FaCheck /> {feature}</li>
                    ))}
                  </ul>
                  <Button
                    className="btn-outline-light"
                    style={{ backgroundColor: "#282E3F" }}
                    onMouseEnter={(e) => (e.currentTarget.style.color = "#fff")}
                    onMouseLeave={(e) => (e.currentTarget.style.color = "#fff")}
                  >
                    {plan.buttonText}
                  </Button>
                </Card.Body>
              </Card>
            </Col>
          ))}
        </Row>
        <h2 className="text-center mt-5 text-white">
          Our Pricing Plans - Over #Keywords
        </h2>
        <Row className="g-4 mt-4">
          {plansOverKeywords.map((plan, idx) => (
            <Col key={idx} md={4}>
              <Card
                className="h-100 text-center p-3 text-white"
                style={{
                  border: "10px solid " + plan.borderColor, // solid border
                  borderRadius: "0px",
                  backgroundColor: "#282E3F",
                }}
              >
                <Card.Body>
                  <Card.Title className="mb-3">{plan.title}</Card.Title>
                  <Card.Subtitle className="mb-3 fs-3">
                    {plan.price}
                  </Card.Subtitle>
                  <ul className="list-unstyled mb-4">
                    {plan.features.map((feature, i) => (
                      <li key={i}><FaCheck /> {feature}</li>
                    ))}
                  </ul>
                  <Button
                    className="btn-outline-light"
                    style={{ backgroundColor: "#282E3F" }}
                    onMouseEnter={(e) => (e.currentTarget.style.color = "#fff")}
                    onMouseLeave={(e) => (e.currentTarget.style.color = "#fff")}
                  >
                    {plan.buttonText}
                  </Button>
                </Card.Body>
              </Card>
            </Col>
          ))}
        </Row>
      </Container>
    </div>
  );
}
