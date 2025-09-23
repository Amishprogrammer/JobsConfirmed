import React, { useState, useEffect } from "react";
import { Tabs, Tab, Form, Button } from "react-bootstrap";

// const BACKEND_API_URL = import.meta.env.REACT_APP_BACKEND_URI;
// console.log("API URL:", BACKEND_API_URL);
export default function AuthTabs() {
  const [isRegister, setIsRegister] = useState(false);
  const [colleges, setColleges] = useState([]);

  useEffect(() => {
    fetch(`http://192.168.1.12:5000/api/colleges/getCollegeNames`)
      .then((res) => res.json())
      .then((data) => setColleges(data))
      .catch((err) => console.error("Error fetching colleges:", err));
  }, []);

  return (
    <div
      className="d-flex flex-column justify-content-center align-items-center flex-grow-1 w-100 p-4"
      style={{ minHeight: "80vh" }}
    >
      <div className="card p-4 shadow w-100" style={{ maxWidth: "400px" }}>
        <Tabs defaultActiveKey="student" className="mb-3" justify>
          {/* ===================== Student ===================== */}
          <Tab eventKey="student" title="Student">
            <h5 className="text-center mb-3">
              {isRegister ? "Student Registration" : "Student Login"}
            </h5>
            <Form>
              {isRegister && (
                <>
                  <Form.Group className="mb-3">
                    <Form.Control type="text" placeholder="Full Name" />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Select>
                      <option>Select College</option>
                      {colleges.map((college) => (
                        <option key={college._id}>{college.name}</option>
                      ))}
                    </Form.Select>
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Select>
                      <option>Experience Level</option>
                      <option>Intern</option>
                      <option>Entry level</option>
                      <option>Mid level</option>
                      <option>Senior level</option>
                    </Form.Select>
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control
                      type="url"
                      placeholder="LinkedIn Profile (optional)"
                    />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control
                      type="url"
                      placeholder="Portfolio URL (optional)"
                    />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="number" placeholder="Graduation Year" />
                  </Form.Group>
                </>
              )}
              <Form.Group className="mb-3">
                <Form.Control type="email" placeholder="Email" />
              </Form.Group>
              <Form.Group className="mb-3">
                <Form.Control type="password" placeholder="Password" />
              </Form.Group>
              <Button className="bg-dark border-0 w-100 mb-2">
                {isRegister ? "Register" : "Login"}
              </Button>
            </Form>
          </Tab>

          {/* ===================== College ===================== */}
          <Tab eventKey="college" title="College">
            <h5 className="text-center mb-3">
              {isRegister ? "College Registration" : "College Login"}
            </h5>
            <Form>
              {isRegister && (
                <>
                  {/* Identity */}
                  <Form.Group className="mb-3">
                    <Form.Control type="text" placeholder="College Name" />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="url" placeholder="College Website" />
                  </Form.Group>

                  {/* Location */}
                  <Form.Group className="mb-3">
                    <Form.Control type="text" placeholder="Address Line 1" />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="text" placeholder="Address Line 2" />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="text" placeholder="City" />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="text" placeholder="State" />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="text" placeholder="Zip Code" />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="text" placeholder="Country" />
                  </Form.Group>

                  {/* Contact */}
                  <Form.Group className="mb-3">
                    <Form.Control type="tel" placeholder="Contact Number" />
                  </Form.Group>

                  {/* POC */}
                  <Form.Group className="mb-3">
                    <Form.Control type="text" placeholder="POC Name" />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="tel" placeholder="POC Number" />
                  </Form.Group>

                  {/* Institution */}
                  <Form.Group className="mb-3">
                    <Form.Select>
                      <option>Range of Students</option>
                      <option>0 - 5000</option>
                      <option>5001 - 10000</option>
                      <option>10001 - 15000</option>
                      <option>15001 - 20000</option>
                      <option>20001 - 25000</option>
                      <option>25001 - 50000</option>
                    </Form.Select>
                  </Form.Group>
                </>
              )}
              <Form.Group className="mb-3">
                <Form.Control type="email" placeholder="Email" />
              </Form.Group>
              <Form.Group className="mb-3">
                <Form.Control type="password" placeholder="Password" />
              </Form.Group>
              <Button className="bg-dark border-0 w-100 mb-2">
                {isRegister ? "Register" : "Login"}
              </Button>
            </Form>
          </Tab>
        </Tabs>

        {/* Toggle Register/Login */}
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
