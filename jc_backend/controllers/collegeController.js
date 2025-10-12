const College = require("../models/College");
const Student = require("../models/Student");
const LoginHistory = require("../models/LoginHistory");
const CollegeHomeContent = require("../models/CollegeHomeContent");
const bcrypt = require("bcryptjs");
const jwt = require("jsonwebtoken");
const { sendCollegeVerificationEmail } = require("../service/emailService");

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
      token: jwt.sign({ email }, process.env.JWT_SECRET, { expiresIn: "7d" }),
    });

    await college.save();

    const collegeHomeContent = new CollegeHomeContent({
      college: college._id,
      content: `<h3>Workspace of <strong>${name}</strong></h3>`,
    });
    await collegeHomeContent.save();

    // Don’t return the password in response
    const safeCollege = college.toObject();
    delete safeCollege.password;

    await sendCollegeVerificationEmail(email, safeCollege.token, name);

    res.status(201).json({
      message: "College registered successfully, please verify your email",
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

    if (!college.isVerified) {
      return res
        .status(403)
        .json({ message: "Please verify your email first" });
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

exports.getCollegeDetails = async (req, res) => {
  try {
    const { token } = req.params;
    if (!token) {
      return res.status(400).json({ message: "Token is required" });
    }

    const college = await College.findOne({ token });
    if (!college) {
      return res.status(404).json({ message: "College not found" });
    }
    console.log("Fetched college for verification:", college.email);
    if (college.isVerified) {
      return res.status(400).json({ message: "College already verified" });
    }
    res.json({ college });
  } catch (error) {
    res
      .status(500)
      .json({
        message: "Error fetching college details",
        error: error.message,
      });
  }
};

exports.verifyCollege = async (req, res) => {
  try {
    const { token } = req.body;
    if (!token) {
      return res.status(400).json({ message: "Token is required" });
    }

    const college = await College.findOne({ token });
    if (!college) {
      console.error("College not found for token:", token);
      return res.status(404).json({ message: "College not found" });
    }

    college.isVerified = true;
    await college.save();

    res.json({ message: "College verified successfully" });
  } catch (error) {
    console.error("Error verifying college:", error.message);
    res
      .status(500)
      .json({ message: "Error verifying college", error: error.message });
  }
};

exports.getHomeContent = async (req, res) => {
  try {
    const { email } = req.params;
    const role = req.user.role;

    let college = null;
    if(role !== "college") {
      const student = await Student.findOne({ email });
      if (!student) {
        return res.status(404).json({ message: "Student not found" });
      }
      console.log("Student's college ID:", student.college);
      college = await College.findOne({ _id: student.college });
    }
    else{
      college = await College.findOne({ email });
    }

    const homeContent = await CollegeHomeContent.findOne({
      college: college._id,
    });
    res.json({ content: homeContent ? homeContent.content : "" });
  } catch (error) {
    console.error("Error fetching home content:", error.message);
    res
      .status(500)
      .json({ message: "Error fetching home content", error: error.message });
  }
};

exports.saveHomeContent = async (req, res) => {
  try {
    const { email } = req.params;
    const { content } = req.body;

    const college = await College.findOne({ email });
    if (!college) {
      return res.status(404).json({ message: "College not found" });
    }

    const homeContent = await CollegeHomeContent.findOneAndUpdate(
      { college: college._id },
      { content },
      { new: true, upsert: true }
    );

    res.json({ message: "Home content updated successfully" });
  } catch (error) {
    console.error("Error saving home content:", error.message);
    res
      .status(500)
      .json({ message: "Error saving home content", error: error.message });
  }
};
