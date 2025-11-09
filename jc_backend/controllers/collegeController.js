const { mongoose } = require("mongoose");
const College = require("../models/College");
const Student = require("../models/Student");
const User = require("../models/User");
const LoginHistory = require("../models/LoginHistory");
const CollegeHomeContent = require("../models/CollegeHomeContent");
const Permission = require("../models/Permission");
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
    const existing = await User.findOne({ email });
    if (existing) {
      return res
        .status(400)
        .json({ message: "College already registered with this email." });
    }
    
    // Create College entry
    const college = new College({
      name,
      college_website,
      address_line1,
      address_line2,
      city,
      state,
      zip_code,
      country,
      contact,
      poc_name,
      poc_number,
      range_of_number_of_students,
      token: jwt.sign({ email }, process.env.JWT_SECRET, { expiresIn: "7d" }),
    });

    await college.save();
    
    // Hash password
    const decodedPassword = Buffer.from(password, 'base64').toString('utf-8');
    const hashedPassword = await bcrypt.hash(decodedPassword, 10);

    // Create Permission entries for the college
    const basicPermissions = await Permission.find({ role: { $in: ["college", "all"] }, type: "basic" });
    const permissionKeys = basicPermissions.map(perm => perm.key);

    // Create User entry
    const user = new User({
      name,
      email,
      password: hashedPassword,
      role: "college",
      college: college._id,
      permissions: permissionKeys,
    });
    await user.save();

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
    let userEmail = "";
    jwt.verify(token, process.env.JWT_SECRET, (err, decoded) => {
      if (err) {
        console.error("Token verification failed:", err.message);
        return res.status(400).json({ message: "Invalid or expired token" });
      }
      userEmail = decoded.email;
    });

    const user = await User.findOne({ email: userEmail, college: college._id, role: "college" });
    if (!user) {
      console.error("User not found for college:", college.name);
      return res.status(404).json({ message: "Associated user not found" });
    }

    if (user.isVerified) {
      return res.status(400).json({ message: "College already verified" });
    }

    res.json({ college });
  } catch (error) {
    console.error("Error fetching college details:", error.message);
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

    let userEmail = "";
    jwt.verify(token, process.env.JWT_SECRET, (err, decoded) => {
      if (err) {
        console.error("Token verification failed:", err.message);
        return res.status(400).json({ message: "Invalid or expired token" });
      }
      userEmail = decoded.email;
    });


    const user = await User.findOne({ email: userEmail, college: college._id, role: "college" });
    if (!user) {
      console.error("User not found for college:", college.name);
      return res.status(404).json({ message: "Associated user not found" });
    }

    user.isVerified = true;
    await user.save();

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
    const { college_id } = req.params;
    const homeContent = await CollegeHomeContent.findOne({
      college: new mongoose.Types.ObjectId(college_id),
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
    const { college_id } = req.params;
    const { content } = req.body;

    const role = req.user.role;
    if (role !== "college") {
      return res.status(403).json({ message: "Not authorized to access this resource" });
    }

    const homeContent = await CollegeHomeContent.findOneAndUpdate(
      { college: new mongoose.Types.ObjectId(college_id) },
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
