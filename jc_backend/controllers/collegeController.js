const { mongoose } = require("mongoose");
const College = require("../models/College");
const Student = require("../models/Student");
const User = require("../models/User");
const LoginHistory = require("../models/LoginHistory");
const CollegeHomeContent = require("../models/CollegeHomeContent");
const Permission = require("../models/Permission");
const bcrypt = require("bcryptjs");
const jwt = require("jsonwebtoken");
const { sendAccountVerificationEmail } = require("../service/emailService");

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
      student_limit: parseInt(range_of_number_of_students),
      keyword_limit: 25,
    });

    await college.save();
    
    // Hash password
    const decodedPassword = Buffer.from(password, 'base64').toString('utf-8');
    const hashedPassword = await bcrypt.hash(decodedPassword, 10);

    // Create Permission entries for the college
    const basicPermissions = await Permission.find({ role: { $in: ["college", "all"] }, type: { $in: ["basic", "addon"] } });
    const permissionKeys = basicPermissions.map(perm => perm.key);
    const token = jwt.sign({ email: email, college_id: college._id }, process.env.JWT_SECRET, { expiresIn: "7d" })
    // Create User entry
    const user = new User({
      name,
      email,
      password: hashedPassword,
      role: "college",
      college: college._id,
      permissions: permissionKeys,
      token: token,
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

    const url = `${process.env.FRONTEND_URI}/verify-account?token=${token}`;
    await sendAccountVerificationEmail(email, name, url);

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
