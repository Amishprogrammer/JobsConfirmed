import React, { useState, useEffect } from "react";
import { Tabs, Tab, Form, Button, Alert } from "react-bootstrap";

// const BACKEND_API_URL = import.meta.env.REACT_APP_BACKEND_URI;
// console.log("API URL:", BACKEND_API_URL);
export default function AuthTabs() {
  const [isRegister, setIsRegister] = useState(false);
  const [colleges, setColleges] = useState([]);
  const [message, setMessage] = useState(null);

  useEffect(() => {
    fetch(`http://192.168.1.12:5000/api/colleges/getCollegeNames`)
      .then((res) => res.json())
      .then((data) => setColleges(data))
      .catch((err) => console.error("Error fetching colleges:", err));
  }, []);

  const [studentData, setStudentData] = useState({
    name: "",
    email: "",
    password: "",
    experience_level: "",
    college_name: "",
    linkedin_url: "",
    portfolio_url: "",
    graduation_year: ""
  });
  
  const handleStudentChange = (e) => {
    setStudentData({ ...studentData, [e.target.name]: e.target.value });
  };

  const handleStudentRegister = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch(`http://192.168.1.12:5000/api/students/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(studentData),
      });
      const data = await res.json();
      setStudentData({
        name: "",
        email: "",
        password: "",
        experience_level: "",
        college_name: "",
        linkedin_url: "",
        portfolio_url: "",
        graduation_year: ""
      });
      setIsRegister(false);
      if (res.ok) {
        setMessage({ type: "success", text: data.message });
      } else {
        setMessage({ type: "danger", text: data.message });
      }
    } catch {
      setMessage({ type: "danger", text: "Network error. Try again." });
    }
  };

  const handleCollegeChange = (e) => {
    setCollegeData({ ...collegeData, [e.target.name]: e.target.value });
  };

  const [collegeData, setCollegeData] = useState({
    name: "",
    college_website: "",
    address_line1: "",
    address_line2: "",
    city: "",
    state: "",
    zip_code: "",
    country: "",
    email: "",
    contact: "",
    poc_name: "",
    poc_number: "",
    range_of_number_of_students: "",
    password: ""
  });

  const handleCollegeRegister = async (e) => {
    console.log(collegeData);
    e.preventDefault();
    try {
      const res = await fetch(`http://192.168.1.12:5000/api/colleges/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(collegeData),
      });
      const data = await res.json();
      setCollegeData({
        name: "",
        college_website: "",
        address_line1: "",
        address_line2: "",
        city: "",
        state: "",
        zip_code: "",
        country: "",
        email: "",
        contact: "",
        poc_name: "",
        poc_number: "",
        range_of_number_of_students: "",
        password: ""
      });
      setIsRegister(false);
      if (res.ok) {
        setMessage({ type: "success", text: data.message });
      } else {
        setMessage({ type: "danger", text: data.message });
      }
    } catch {
      setMessage({ type: "danger", text: "Network error. Try again." });
    }
  };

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
            {message && <Alert variant={message.type}>{message.text}</Alert>}
            <Form onSubmit={isRegister ? handleStudentRegister : undefined}>
              {isRegister && (
                <>
                  <Form.Group className="mb-3">
                    <Form.Control type="text"
                      name="name"
                      placeholder="Full Name"
                      value={studentData.name}
                      onChange={handleStudentChange}
                      required />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Select name="college_name"
                      value={studentData.college_name}
                      onChange={handleStudentChange}
                      required>
                      <option>Select College</option>
                      {colleges.map((college) => (
                        <option key={college._id}>{college.name}</option>
                      ))}
                    </Form.Select>
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Select name="experience_level"
                      value={studentData.experience_level}
                      onChange={handleStudentChange}
                      required>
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
                      name="linkedin_url"
                      placeholder="LinkedIn URL"
                      value={studentData.linkedin_url}
                      onChange={handleStudentChange}
                    />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control
                      type="url"
                      name="portfolio_url"
                      placeholder="Portfolio URL"
                      value={studentData.portfolio_url}
                      onChange={handleStudentChange}
                    />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Select
                      name="graduation_year"
                      value={studentData.graduation_year}
                      onChange={handleStudentChange}
                    >
                      <option value="">Graduation Year</option>
                      {Array.from({ length: 4 }, (_, i) => {
                        const year = new Date().getFullYear() + i;
                        return <option key={year}>{year}</option>;
                      })}
                    </Form.Select>
                  </Form.Group>
                </>
              )}
              <Form.Group className="mb-3">
                <Form.Control type="email"
                  name="email"
                  placeholder="Email"
                  value={studentData.email}
                  onChange={handleStudentChange}
                  required />
              </Form.Group>
              <Form.Group className="mb-3">
                <Form.Control type="password"
                  name="password"
                  placeholder="Password"
                  value={studentData.password}
                  onChange={handleStudentChange}
                  required />
              </Form.Group>
              <Button type="submit" className="bg-dark border-0 w-100 mb-2">
                {isRegister ? "Register" : "Login"}
              </Button>
            </Form>
          </Tab>

          {/* ===================== College ===================== */}
          <Tab eventKey="college" title="College">
            <h5 className="text-center mb-3">
              {isRegister ? "College Registration" : "College Login"}
            </h5>
            {message && <Alert variant={message.type}>{message.text}</Alert>}
            <Form onSubmit={isRegister ? handleCollegeRegister : undefined}>
              {isRegister && (
                <>
                  {/* Identity */}
                  <Form.Group className="mb-3">
                    <Form.Control type="text"
                      name="name"
                      placeholder="College Name"
                      value={collegeData.name}
                      onChange={handleCollegeChange}
                      required />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="url"
                      name="college_website"
                      placeholder="College Website"
                      value={collegeData.college_website}
                      onChange={handleCollegeChange}
                      required />
                  </Form.Group>

                  {/* Location */}
                  <Form.Group className="mb-3">
                    <Form.Control type="text"
                      name="address_line1"
                      placeholder="Address Line 1"
                      value={collegeData.address_line1}
                      onChange={handleCollegeChange}
                      required />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="text"
                      name="address_line2"
                      placeholder="Address Line 2"
                      value={collegeData.address_line2}
                      onChange={handleCollegeChange} />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="text"
                      name="city"
                      placeholder="City"
                      value={collegeData.city}
                      onChange={handleCollegeChange}
                      required />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="text"
                      name="state"
                      placeholder="State"
                      value={collegeData.state}
                      onChange={handleCollegeChange}
                      required />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="text"
                      name="zip_code"
                      placeholder="Zip Code"
                      value={collegeData.zip_code}
                      onChange={handleCollegeChange}
                      required />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="text"
                      name="country"
                      placeholder="Country"
                      value={collegeData.country}
                      onChange={handleCollegeChange}
                      required />
                  </Form.Group>

                  {/* Contact */}
                  <Form.Group className="mb-3">
                    <Form.Control type="tel"
                      name="contact"
                      placeholder="Contact Number"
                      value={collegeData.contact}
                      onChange={handleCollegeChange}
                      required />
                  </Form.Group>

                  {/* POC */}
                  <Form.Group className="mb-3">
                    <Form.Control type="text"
                      name="poc_name"
                      placeholder="POC Name"
                      value={collegeData.poc_name}
                      onChange={handleCollegeChange}
                      required />
                  </Form.Group>
                  <Form.Group className="mb-3">
                    <Form.Control type="tel"
                      name="poc_number"
                      placeholder="POC Number"
                      value={collegeData.poc_number}
                      onChange={handleCollegeChange}
                      required />
                  </Form.Group>

                  {/* Institution */}
                  <Form.Group className="mb-3">
                    <Form.Select name="range_of_number_of_students"
                      value={collegeData.range_of_number_of_students}
                      onChange={handleCollegeChange}>
                      <option value="">Number of Students</option>
                      {Array.from({ length: 10 }, (_, i) => {
                        const start = i * 5000;
                        const end = start + 5000;
                        return (
                          <option key={i}>
                            {start === 0 ? "1" : start + 1} - {end}
                          </option>
                        );
                      })}
                      <option>50001+</option>
                    </Form.Select>
                  </Form.Group>
                </>
              )}
              <Form.Group className="mb-3">
                <Form.Control type="email"
                  name="email"
                  placeholder="Email"
                  value={collegeData.email}
                  onChange={handleCollegeChange}
                  required />
              </Form.Group>
              <Form.Group className="mb-3">
                <Form.Control type="password"
                  name="password"
                  placeholder="Password"
                  value={collegeData.password}
                  onChange={handleCollegeChange}
                  required />
              </Form.Group>
              <Button type="submit" className="bg-dark border-0 w-100 mb-2">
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
