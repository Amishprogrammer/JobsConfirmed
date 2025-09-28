const Student = require("../models/Student");
const LoginHistory = require("../models/LoginHistory");
const bcrypt = require("bcryptjs");
const jwt = require("jsonwebtoken");

// Register a student
exports.registerStudent = async (req, res) => {
  try {
    const {
      name,
      email,
      password,
      experience_level,
      college,
      linkedin_url,
      portfolio_url,
      graduation_year,
    } = req.body;

    // Check if already exists
    const existingStudent = await Student.findOne({ email });
    if (existingStudent) {
      return res.status(400).json({ message: "Student already registered" });
    }

    // Hash password
    const hashedPassword = await bcrypt.hash(password, 10);
    const student = new Student({
      name,
      email,
      password: hashedPassword,
      experience_level,
      college,
      linkedin_url,
      portfolio_url,
      graduation_year,
    });

    await student.save();

    res
      .status(201)
      .json({ message: "Student registered successfully", student });
  } catch (error) {
    res
      .status(500)
      .json({ message: "Error registering student", error: error.message });
  }
};

// Get all students
exports.getStudents = async (req, res) => {
  try {
    const students = await Student.find();
    res.json(students);
  } catch (error) {
    res
      .status(500)
      .json({ message: "Error fetching students", error: error.message });
  }
};

// Login student
exports.loginStudent = async (req, res) => {
  try {
    const { email, password, location, deviceInfo } = req.body;
    const student = await Student.findOne({ email });
    if (!student) {
      return res.status(400).json({ message: "Invalid credentials" });
    }

    const isMatch = await bcrypt.compare(password, student.password);
    if (!isMatch) {
      return res.status(400).json({ message: "Invalid credentials" });
    }

    const token = jwt.sign(
      { id: student._id, role: "student", email: student.email },
      process.env.JWT_SECRET,
      { expiresIn: "12h" }
    );

    LoginHistory.create({
      userAgent: deviceInfo?.userAgent || "",
      platform: deviceInfo?.platform || "",
      language: deviceInfo?.language || "",
      screenWidth: deviceInfo?.screenWidth || 0,
      screenHeight: deviceInfo?.screenHeight || 0,
      timezone: deviceInfo?.timezone || "",
      isMobile: deviceInfo?.isMobile || false,
      latitude: location.latitude,
      longitude: location.longitude,
      role: "student",
      student: student._id,
      college: student.college,
    });

    res.json({
      message: "Login successful",
      student: {
        name: student.name,
        email: student.email,
        role: "student",
        token: token,
        college: student.college,
      },
    });
  } catch (error) {
    res.status(500).json({ message: "Error logging in", error: error.message });
  }
};

exports.logoutStudent = (req, res) => {
  res.json({ message: "Logged out successfully" });
};
