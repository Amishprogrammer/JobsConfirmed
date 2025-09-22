import React, { useState } from "react";
import { Tabs, Tab, Form, Button } from "react-bootstrap";

export default function AuthTabs() {
  const [isRegister, setIsRegister] = useState(false);

  return (
    <div className="d-flex flex-column justify-content-center align-items-center flex-grow-1" style={{ minHeight: "70vh" }}>
      <div className="card p-4 shadow" style={{ minWidth: "300px", maxWidth: "400px" }}>
        <Tabs defaultActiveKey="student" className="mb-3" justify>
          <Tab eventKey="student" title="Student">
            <h5 className="text-center">{isRegister ? "Student Registration" : "Student Login"}</h5>
            <Form>
              {isRegister && <Form.Group className="mb-3"><Form.Control type="text" placeholder="Full Name" /></Form.Group>}
              <Form.Group className="mb-3"><Form.Control type="email" placeholder="Email" /></Form.Group>
              <Form.Group className="mb-3"><Form.Control type="password" placeholder="Password" /></Form.Group>
              <Button className="w-100 mb-2">{isRegister ? "Register" : "Login"}</Button>
            </Form>
          </Tab>
          <Tab eventKey="college" title="College">
            <h5 className="text-center">{isRegister ? "College Registration" : "College Login"}</h5>
            <Form>
              {isRegister && <Form.Group className="mb-3"><Form.Control type="text" placeholder="College Name" /></Form.Group>}
              <Form.Group className="mb-3"><Form.Control type="email" placeholder="Email" /></Form.Group>
              <Form.Group className="mb-3"><Form.Control type="password" placeholder="Password" /></Form.Group>
              <Button className="w-100 mb-2">{isRegister ? "Register" : "Login"}</Button>
            </Form>
          </Tab>
        </Tabs>
        <div className="text-center mt-2">
          {isRegister ? "Already have an account?" : "New user?"}{" "}
          <Button variant="link" onClick={() => setIsRegister(!isRegister)}>
            {isRegister ? "Login here" : "Register here"}
          </Button>
        </div>
      </div>
    </div>
  );
}
