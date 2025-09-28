const College = require("../models/College");
const LoginHistory = require("../models/LoginHistory");
const bcrypt = require("bcryptjs");
const jwt = require("jsonwebtoken");

exports.getCollegeNames = async (req, res) => {
  try {
    const colleges = await College.find().select("name");
    res.json(colleges);
  } catch (err) {
    res.status(500).json({ error: "Failed to fetch colleges" });
  }
};

exports.registerCollege = async (req, res) => {
  try {
    const {
      name,
      college_website,
      address_line1,
      address_line2,
      city,
      state,
      zip_code,
      country,
      email,
      contact,
      poc_name,
      poc_number,
      range_of_number_of_students,
      password,
    } = req.body;

    if (!name || !email || !password) {
      return res
        .status(400)
        .json({ message: "Name, email, and password are required" });
    }

    // Check if email already exists
    const existing = await College.findOne({ email });
    if (existing) {
      return res
        .status(400)
        .json({ message: "College already registered with this email" });
    }

    // Hash password
    const hashedPassword = await bcrypt.hash(password, 10);

    const college = new College({
      name,
      college_website,
      address_line1,
      address_line2,
      city,
      state,
      zip_code,
      country,
      email,
      contact,
      poc_name,
      poc_number,
      range_of_number_of_students,
      password: hashedPassword,
    });

    await college.save();

    // Don’t return the password in response
    const safeCollege = college.toObject();
    delete safeCollege.password;

    res.status(201).json({
      message: "College registered successfully",
      college: safeCollege,
    });
  } catch (error) {
    res
      .status(500)
      .json({ message: "Error registering college", error: error.message });
  }
};

exports.loginCollege = async (req, res) => {
  try {
    const { email, password, location, deviceInfo } = req.body;
    const college = await College.findOne({ email });
    if (!college) {
      return res.status(400).json({ message: "Invalid credentials" });
    }

    const isMatch = await bcrypt.compare(password, college.password);
    if (!isMatch) {
      return res.status(400).json({ message: "Invalid credentials" });
    }

    const token = jwt.sign(
      { id: college._id, role: "college", email: college.email },
      process.env.JWT_SECRET,
      { expiresIn: "12h" }
    );

    LoginHistory.create({
      user: college._id,
      userAgent: deviceInfo?.userAgent || "",
      platform: deviceInfo?.platform || "",
      language: deviceInfo?.language || "",
      screenWidth: deviceInfo?.screenWidth || 0,
      screenHeight: deviceInfo?.screenHeight || 0,
      timezone: deviceInfo?.timezone || "",
      isMobile: deviceInfo?.isMobile || false,
      latitude: location.latitude,
      longitude: location.longitude,
      role: "college",
      college: college._id,
    });

    res.json({
      message: "Login successful",
      college: {
        name: college.name,
        email: college.email,
        role: "college",
        token: token,
        college: college._id,
      },
    });
  } catch (error) {
    console.error("Login error:", error.message);
    res.status(500).json({ message: "Error logging in", error: error.message });
  }
};

exports.logoutCollege = (req, res) => {
  res.json({ message: "Logged out successfully" });
};
