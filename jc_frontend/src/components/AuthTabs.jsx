import { useState, useEffect, useRef } from "react";
import { Tabs, Tab, Form, Button, Alert, InputGroup } from "react-bootstrap";
import { useNavigate } from "react-router-dom";
import CaptchaCanvas from "./CaptchaCanvas";
import opaqueLogo from "../assets/logo/opaqueLogo.png";
import { FaEye, FaEyeSlash } from "react-icons/fa";
import { apiFetch } from "../utils/APIFetcher";

const BACKEND_API_URL = import.meta.env.VITE_BACKEND_URI;

export default function AuthTabs() {
  const [isRegister, setIsRegister] = useState(false);
  const [registering, setRegistering] = useState(false);
  const [logging, setLogging] = useState(false);
  const [colleges, setColleges] = useState([]);
  const [message, setMessage] = useState(null);
  const [countries, setCountries] = useState([]);
  const [states, setStates] = useState([]);
  const [cities, setCities] = useState([]);
  const [studentRanges, setStudentRanges] = useState([]);
  const [professionalLevels, setProfessionalLevels] = useState([]);
  const [captchaValueCollege, setCaptchaValueCollege] = useState("");
  const [captchaInputCollege, setCaptchaInputCollege] = useState("");
  const [captchaValueStudent, setCaptchaValueStudent] = useState("");
  const [captchaInputStudent, setCaptchaInputStudent] = useState("");
  const [captchaValueAuth, setCaptchaValueAuth] = useState("");
  const [captchaInputAuth, setCaptchaInputAuth] = useState("");
  const [location, setLocation] = useState(null);
  const [locationError, setLocationError] = useState("");
  const [deviceInfo, setDeviceInfo] = useState({});
  const [showPassword, setShowPassword] = useState(false);
  const navigate = useNavigate();
  const captchaRefCollege = useRef();
  const captchaRefStudent = useRef();
  const captchaRefAuth = useRef();

  let hideTimeout = null;

  const handleShowPassword = () => {
    // Show password temporarily
    setShowPassword(true);

    // Hide again after 1 second
    clearTimeout(hideTimeout);
    hideTimeout = setTimeout(() => {
      setShowPassword(false);
    }, 500);
  };

  const getLocation = () => {
    if (!navigator.geolocation) {
      setLocationError("Geolocation is not supported by your browser");
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const coords = {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
        };
        setLocation(coords);
      },
      (err) => {
        setLocationError(err.message);
      }
    );
  };

  useEffect(() => {
    getLocation();
  }, []);

  function getDeviceInfo() {
    const { userAgent, platform, language } = navigator;

    const screenWidth = window.screen.width;
    const screenHeight = window.screen.height;

    const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;

    const isMobile = /Mobi|Android/i.test(userAgent);

    return {
      userAgent,
      platform,
      language,
      screenWidth,
      screenHeight,
      timezone,
      isMobile,
    };
  }

  useEffect(() => {
    setDeviceInfo(getDeviceInfo());
  }, []);

  useEffect(() => {
    if (!isRegister || studentRanges.length) return;

    fetch(`${BACKEND_API_URL}/api/student-ranges`)
      .then((res) => res.json())
      .then((data) => setStudentRanges(data))
      .catch((err) => console.error("Error fetching student ranges:", err));
  }, [isRegister, BACKEND_API_URL]);

  useEffect(() => {
    if (!isRegister || professionalLevels.length) return;

    fetch(`${BACKEND_API_URL}/api/professional-levels`)
      .then((res) => res.json())
      .then((data) => setProfessionalLevels(data))
      .catch((err) =>
        console.error("Error fetching professional levels:", err)
      );
  }, [isRegister, BACKEND_API_URL]);

  useEffect(() => {
    if (!isRegister || colleges.length) return;
    fetch(`${BACKEND_API_URL}/api/colleges/getCollegeNames`)
      .then((res) => res.json())
      .then((data) => setColleges(data))
      .catch((err) => console.error("Error fetching colleges:", err));
  }, [isRegister, BACKEND_API_URL]);

  useEffect(() => {
    if (!isRegister || countries.length) return;

    fetch(`${BACKEND_API_URL}/api/locations/countries`)
      .then((res) => res.json())
      .then((data) => setCountries(data))
      .catch((err) => console.error("Error fetching countries:", err));
  }, [isRegister, BACKEND_API_URL]);

  const encodePassword = (password) => {
    // Use btoa to encode the password in base64
    return btoa(password);
  };

  const [studentData, setStudentData] = useState({
    name: "",
    email: "",
    password: "",
    experience_level: "",
    college: "",
    linkedin_url: "",
    portfolio_url: "",
    graduation_year: "",
  });

  const handleStudentChange = (e) => {
    setStudentData({ ...studentData, [e.target.name]: e.target.value });
  };

  const handleStudentRegister = async (e) => {
    e.preventDefault();
    try {
      setRegistering(true);
      if (captchaInputStudent.trim() !== captchaValueStudent.trim()) {
        captchaRefStudent.current.regenerate();
        setCaptchaInputStudent("");
        throw new Error("Captcha does not match. Please try again.");
      }
      // Encode password before sending
      const encodedPassword = encodePassword(studentData.password);
      const res = await apiFetch(`${BACKEND_API_URL}/api/students/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...studentData, password: encodedPassword }),
      });
      const data = await res.json();
      setStudentData({
        name: "",
        email: "",
        password: "",
        experience_level: "",
        college: "",
        linkedin_url: "",
        portfolio_url: "",
        graduation_year: "",
      });
      setIsRegister(false);
      setCaptchaInputStudent("");
      if (res.ok) {
        setMessage({ type: "success", text: data.message });
      } else {
        setMessage({ type: "danger", text: data.message });
      }
    } catch {
      setMessage({ type: "danger", text: "Network error. Try again." });
    } finally {
      setRegistering(false);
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
    password: "",
  });

  const handleCollegeRegister = async (e) => {
    e.preventDefault();

    try {
      setRegistering(true);
      if (captchaInputCollege.trim() !== captchaValueCollege.trim()) {
        captchaRefCollege.current.regenerate();
        setCaptchaInputCollege("");
        throw new Error("Captcha does not match. Please try again.");
      }
      // Encode password before sending
      const encodedPassword = encodePassword(collegeData.password);
      const res = await apiFetch(`${BACKEND_API_URL}/api/colleges/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...collegeData, password: encodedPassword }),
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
        password: "",
      });
      setIsRegister(false);
      setCaptchaInputCollege("");
      if (res.ok) {
        setMessage({ type: "success", text: data.message });
      } else {
        setMessage({ type: "danger", text: data.message });
      }
    } catch {
      setMessage({ type: "danger", text: "Network error. Try again." });
    } finally {
      setRegistering(false);
    }
  };

  const handleCountryChange = async (e) => {
    const countryId = e.target.value;
    setCollegeData((prev) => ({
      ...prev,
      country: countryId,
      state: "",
      city: "",
    }));

    setStates([]);
    setCities([]);

    if (countryId) {
      try {
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/locations/states/${countryId}`
        );
        const data = await res.json();
        setStates(data);
      } catch (err) {
        console.error("Error fetching states:", err);
      }
    }
  };

  const handleStateChange = async (e) => {
    const stateId = e.target.value;
    setCollegeData((prev) => ({ ...prev, state: stateId, city: "" }));

    setCities([]);

    if (stateId) {
      try {
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/locations/cities/${stateId}`
        );
        const data = await res.json();
        setCities(data);
      } catch (err) {
        console.error("Error fetching cities:", err);
      }
    }
  };

  const [authData, setAuthData] = useState({
    email: "",
    password: "",
  });

  const handleAuthChange = (e) => {
    setAuthData({ ...authData, [e.target.name]: e.target.value });
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    try {
      setLogging(true);
      if (captchaInputAuth.trim() !== captchaValueAuth.trim()) {
        captchaRefAuth.current.regenerate();
        setCaptchaInputAuth("");
        throw new Error("Captcha does not match. Please try again.");
      }

      if (!location) {
        throw new Error(
          locationError || "Unable to fetch location. Refresh and try again."
        );
      }

      const res = await apiFetch(`${BACKEND_API_URL}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: authData.email,
          password: encodePassword(authData.password),
          location: location,
          deviceInfo: deviceInfo,
        }),
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.message || "Login failed");

      setMessage({ type: "success", text: data.message });
      const { name, email } = data.user;
      localStorage.setItem("user", JSON.stringify({ name, email }));
      localStorage.setItem("role", data.user.role);
      localStorage.setItem("token", data.user.token);
      localStorage.setItem("college_id", data.user.college);
      localStorage.setItem(
        "user_permissions",
        JSON.stringify(data.user.permissions || [])
      );
      navigate("/dashboard");
    } catch (err) {
      console.error(err.message);
      setMessage({ type: "danger", text: err.message });
      setCaptchaInputAuth("");
      captchaRefAuth.current.regenerate();
      setAuthData({ email: "", password: "" });
    } finally {
      setLogging(false);
    }
  };

  return (
    <div
      className="d-flex flex-column justify-content-center align-items-center flex-grow-1 w-100 p-4"
      style={{ minHeight: "80vh", backgroundColor: "#EBECF2" }}
    >
      <div className="mb-2 text-center d-flex align-items-center justify-content-center gap-2">
        <img src={opaqueLogo} alt="JobsConfirmed Logo" width={40} height={40} />
        <h2 className="mb-1">JobsConfirmed</h2>
      </div>
      <p className="text-muted mb-2 text-center">
        Empowering Careers, Connecting Futures
      </p>
      <div className="card p-4 shadow w-100" style={{ maxWidth: "400px" }}>
        {isRegister ? (
          <Tabs defaultActiveKey="student" className="mb-3" justify>
            {/* ===================== Student ===================== */}
            <Tab eventKey="student" title="Student">
              <h5 className="text-center mb-3">
                Register yourself as a student
              </h5>
              {message && <Alert variant={message.type}>{message.text}</Alert>}
              <Form onSubmit={handleStudentRegister}>
                <Form.Group className="mb-3">
                  <Form.Control
                    type="text"
                    name="name"
                    placeholder="Full Name"
                    value={studentData.name}
                    onChange={handleStudentChange}
                    minLength={10}
                    maxLength={100}
                    required
                  />
                </Form.Group>
                <Form.Group className="mb-3">
                  <Form.Select
                    name="college"
                    value={studentData.college}
                    onChange={handleStudentChange}
                    required
                  >
                    <option value="">Select College</option>
                    {colleges.map((college) => (
                      <option key={college._id} value={college._id}>
                        {college.name}
                      </option>
                    ))}
                  </Form.Select>
                </Form.Group>
                <Form.Group className="mb-3">
                  <Form.Select
                    name="experience_level"
                    value={studentData.experience_level}
                    onChange={handleStudentChange}
                    required
                  >
                    <option value="">Experience Level</option>
                    {professionalLevels.map((p) => (
                      <option key={p._id} value={p._id}>
                        {p.label}
                      </option>
                    ))}
                  </Form.Select>
                </Form.Group>
                <Form.Group className="mb-3">
                  <Form.Control
                    type="url"
                    name="linkedin_url"
                    placeholder="LinkedIn URL"
                    value={studentData.linkedin_url}
                    onChange={handleStudentChange}
                    minLength={16}
                    maxLength={100}
                    required
                  />
                </Form.Group>
                <Form.Group className="mb-3">
                  <Form.Control
                    type="url"
                    name="portfolio_url"
                    placeholder="Portfolio URL"
                    value={studentData.portfolio_url}
                    onChange={handleStudentChange}
                    minLength={16}
                    maxLength={100}
                    required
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
                <Form.Group className="mb-3">
                  <Form.Control
                    type="email"
                    name="email"
                    placeholder="Email"
                    value={studentData.email}
                    onChange={handleStudentChange}
                    required
                  />
                </Form.Group>
                <Form.Group className="mb-3">
                  <InputGroup>
                    <Form.Control
                      type={showPassword ? "text" : "password"}
                      name="password"
                      placeholder="Password"
                      value={studentData.password}
                      onChange={handleStudentChange}
                      pattern="^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@#$%^&*])[A-Za-z\d@#$%^&*]{8,24}$"
                      title="Password must be 8-24 characters, include uppercase, lowercase, a number, and one special character (@,#,$,%,^,&,*)."
                      required
                    />
                    <InputGroup.Text
                      onClick={() => handleShowPassword()}
                      style={{ cursor: "pointer" }}
                    >
                      {showPassword ? <FaEyeSlash /> : <FaEye />}
                    </InputGroup.Text>
                  </InputGroup>
                </Form.Group>
                <Form.Group className="mb-2 d-flex justify-content-center">
                  <CaptchaCanvas
                    ref={captchaRefStudent}
                    onChange={setCaptchaValueStudent}
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Control
                    type="text"
                    placeholder="Enter captcha"
                    value={captchaInputStudent}
                    onChange={(e) => setCaptchaInputStudent(e.target.value)}
                    minLength={6}
                    maxLength={6}
                    required
                  />
                </Form.Group>
                <Button
                  type="submit"
                  className="border-0 w-100 mb-2"
                  style={{ backgroundColor: "#282E3F" }}
                  disabled={registering}
                >
                  Register
                </Button>
              </Form>
            </Tab>

            {/* ===================== College ===================== */}
            <Tab eventKey="college" title="College">
              <h5 className="text-center mb-3">
                Register yourself as a college
              </h5>
              {message && <Alert variant={message.type}>{message.text}</Alert>}
              <Form onSubmit={handleCollegeRegister}>
                {/* Identity */}
                <Form.Group className="mb-3">
                  <Form.Control
                    type="text"
                    name="name"
                    placeholder="College Name"
                    value={collegeData.name}
                    onChange={handleCollegeChange}
                    minLength={16}
                    maxLength={100}
                    required
                  />
                </Form.Group>
                <Form.Group className="mb-3">
                  <Form.Control
                    type="url"
                    name="college_website"
                    placeholder="College Website"
                    value={collegeData.college_website}
                    onChange={handleCollegeChange}
                    minLength={16}
                    maxLength={100}
                    required
                  />
                </Form.Group>

                {/* Location */}
                <Form.Group className="mb-3">
                  <Form.Select
                    name="country"
                    value={collegeData.country}
                    onChange={handleCountryChange}
                    required
                  >
                    <option value="">Select Country</option>
                    {countries.map((c) => (
                      <option key={c._id} value={c._id}>
                        {c.name}
                      </option>
                    ))}
                  </Form.Select>
                </Form.Group>
                <Form.Group className="mb-3">
                  <Form.Select
                    name="state"
                    value={collegeData.state}
                    onChange={handleStateChange}
                    required
                  >
                    <option value="">Select State</option>
                    {states.map((s) => (
                      <option key={s._id} value={s._id}>
                        {s.name}
                      </option>
                    ))}
                  </Form.Select>
                </Form.Group>
                <Form.Group className="mb-3">
                  <Form.Select
                    name="city"
                    value={collegeData.city}
                    onChange={handleCollegeChange}
                    required
                  >
                    <option value="">Select City</option>
                    {cities.map((city) => (
                      <option key={city._id} value={city._id}>
                        {city.name}
                      </option>
                    ))}
                  </Form.Select>
                </Form.Group>
                <Form.Group className="mb-3">
                  <Form.Control
                    type="text"
                    name="zip_code"
                    placeholder="Zip Code"
                    value={collegeData.zip_code}
                    onChange={handleCollegeChange}
                    maxLength={9}
                    pattern="^[a-zA-Z0-9]{1,9}$"
                    title="Zip code must be alphanumeric and up to 9 characters."
                    required
                  />
                </Form.Group>
                <Form.Group className="mb-3">
                  <Form.Control
                    type="text"
                    name="address_line1"
                    placeholder="Address Line 1"
                    value={collegeData.address_line1}
                    onChange={handleCollegeChange}
                    minLength={16}
                    maxLength={100}
                    required
                  />
                </Form.Group>
                <Form.Group className="mb-3">
                  <Form.Control
                    type="text"
                    name="address_line2"
                    placeholder="Address Line 2"
                    value={collegeData.address_line2}
                    onChange={handleCollegeChange}
                    minLength={16}
                    maxLength={100}
                    required
                  />
                </Form.Group>

                {/* Contact */}
                <Form.Group className="mb-3">
                  <Form.Control
                    type="tel"
                    name="contact"
                    placeholder="Contact Number"
                    value={collegeData.contact}
                    onChange={handleCollegeChange}
                    pattern="^[0-9]{10}$"
                    title="Contact number must be exactly 10 digits."
                    required
                  />
                </Form.Group>

                {/* POC */}
                <Form.Group className="mb-3">
                  <Form.Control
                    type="text"
                    name="poc_name"
                    placeholder="POC Name"
                    value={collegeData.poc_name}
                    onChange={handleCollegeChange}
                    minLength={8}
                    maxLength={50}
                    required
                  />
                </Form.Group>
                <Form.Group className="mb-3">
                  <Form.Control
                    type="tel"
                    name="poc_number"
                    placeholder="POC Number"
                    value={collegeData.poc_number}
                    onChange={handleCollegeChange}
                    pattern="^[0-9]{10}$"
                    title="POC number must be exactly 10 digits."
                    required
                  />
                </Form.Group>

                {/* Institution */}
                <Form.Group className="mb-3">
                  <Form.Select
                    name="range_of_number_of_students"
                    value={collegeData.range_of_number_of_students}
                    onChange={handleCollegeChange}
                    required
                  >
                    <option value="">Number of Students</option>
                    {studentRanges.map((range) => (
                      <option key={range._id} value={range.upperBound}>
                        {range.label}
                      </option>
                    ))}
                  </Form.Select>
                </Form.Group>
                <Form.Group className="mb-3">
                  <Form.Control
                    type="email"
                    name="email"
                    placeholder="Email"
                    value={collegeData.email}
                    onChange={handleCollegeChange}
                    required
                  />
                </Form.Group>
                <Form.Group className="mb-3">
                  <InputGroup>
                    <Form.Control
                      type={showPassword ? "text" : "password"}
                      name="password"
                      placeholder="Password"
                      value={collegeData.password}
                      onChange={handleCollegeChange}
                      minLength={8}
                      maxLength={24}
                      pattern="^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@#$%^&*])[A-Za-z\d@#$%^&*]{8,24}$"
                      title="Password must be 8-24 characters, include uppercase, lowercase, a number, and one special character (@,#,$,%,^,&,*)."
                      required
                    />
                    <InputGroup.Text
                      onClick={handleShowPassword}
                      style={{ cursor: "pointer" }}
                      title="Click to peek password"
                    >
                      <FaEye />
                    </InputGroup.Text>
                  </InputGroup>
                </Form.Group>
                <Form.Group className="mb-2 d-flex justify-content-center">
                  <CaptchaCanvas
                    ref={captchaRefCollege}
                    onChange={setCaptchaValueCollege}
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Control
                    type="text"
                    placeholder="Enter captcha"
                    value={captchaInputCollege}
                    onChange={(e) => setCaptchaInputCollege(e.target.value)}
                    minLength={6}
                    maxLength={6}
                    required
                  />
                </Form.Group>
                <Button
                  type="submit"
                  className="border-0 w-100 mb-2"
                  style={{ backgroundColor: "#282E3F" }}
                  disabled={registering}
                >
                  Register
                </Button>
              </Form>
            </Tab>
          </Tabs>
        ) : (
          <>
            <h3 className="text-center mb-3">Login Here</h3>
            {message && <Alert variant={message.type}>{message.text}</Alert>}
            <Form onSubmit={handleLogin}>
              <Form.Group className="mb-3">
                <Form.Control
                  type="email"
                  name="email"
                  placeholder="Email"
                  value={authData.email}
                  onChange={handleAuthChange}
                  required
                />
              </Form.Group>
              <Form.Group className="mb-3">
                <InputGroup>
                  <Form.Control
                    type={showPassword ? "text" : "password"}
                    name="password"
                    placeholder="Password"
                    value={authData.password}
                    onChange={handleAuthChange}
                    minLength={8}
                    maxLength={24}
                    pattern="^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@#$%^&*])[A-Za-z\d@#$%^&*]{8,24}$"
                    title="Password must be 8-24 characters, include uppercase, lowercase, a number, and one special character (@,#,$,%,^,&,*)."
                    required
                  />
                  <InputGroup.Text
                    onClick={handleShowPassword}
                    style={{ cursor: "pointer" }}
                    title="Click to peek password"
                  >
                    <FaEye />
                  </InputGroup.Text>
                </InputGroup>
              </Form.Group>
              <Form.Group className="mb-2 d-flex justify-content-center">
                <CaptchaCanvas
                  ref={captchaRefAuth}
                  onChange={setCaptchaValueAuth}
                />
              </Form.Group>

              <Form.Group className="mb-3">
                <Form.Control
                  type="text"
                  placeholder="Enter captcha"
                  value={captchaInputAuth}
                  onChange={(e) => setCaptchaInputAuth(e.target.value)}
                  minLength={6}
                  maxLength={6}
                  required
                />
              </Form.Group>
              <Button
                type="submit"
                className="border-0 w-100 mb-2"
                style={{ backgroundColor: "#282E3F" }}
                disabled={logging}
              >
                Login
              </Button>
            </Form>
          </>
        )}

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
