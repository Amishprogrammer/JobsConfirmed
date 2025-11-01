const Student = require("../models/Student");
const College = require("../models/College");
const User = require("../models/User");
const LoginHistory = require("../models/LoginHistory");
const bcrypt = require("bcryptjs");
const jwt = require("jsonwebtoken");
const { name } = require("ejs");
const mongoose = require("mongoose");
const JobClick = require("../models/JobClick");
const ProfileClick = require("../models/ProfileClick");
const LinkedInCreds = require("../models/LinkedInCreds");
const crypto = require("crypto");

// AES Decryption function
function decryptAES(cipherBase64, ivBase64, base64Key, authTagBase64) {
  if (!cipherBase64 || !ivBase64 || !base64Key || !authTagBase64) {
    throw new Error("Missing one of the required AES parameters");
  }
  const key = Buffer.from(base64Key, "base64");
  const iv = Buffer.from(ivBase64, "base64");
  const cipherText = Buffer.from(cipherBase64, "base64");
  const authTag = Buffer.from(authTagBase64, "base64");
  
  const decipher = crypto.createDecipheriv("aes-256-gcm", key, iv);
  decipher.setAuthTag(authTag);
  let decrypted = decipher.update(cipherText);
  decrypted = Buffer.concat([decrypted, decipher.final()]);
  return decrypted.toString("utf8");
}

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
    const existingUser = await User.findOne({ email });
    if (existingUser) {
      return res.status(400).json({ message: "Student already registered with this email." });
    }

    // Hash password
    const hashedPassword = await bcrypt.hash(password, 10);

    // Create User entry
    const user = new User({
      email,
      password: hashedPassword,
      role: "student",
      college,
    });
    await user.save();

    const student = new Student({
      user: user._id,
      name,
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

exports.loginStudent = async (req, res) => {
  try {
    const { email, password, location, deviceInfo } = req.body;
    const student = await Student.findOne({ email });
    if (!student) {
      return res.status(400).json({ message: "Invalid credentials" });
    }

    if (!student.isVerified) {
      return res.status(403).json({ message: "Your account is not verified" });
    }

    if (student.isBlocked) {
      return res.status(403).json({ message: "Your account is blocked" });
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

exports.getStudentProfile = async (req, res) => {
  try {
    const { email, role } = req.user;
    if (role !== "student") {
      return res.status(403).json({ message: "Only accessible to students." });
    }
    let student = await Student.findOne({ email }).lean();
    if (!student) {
      return res.status(400).json({ message: "Invalid credentials" });
    }
    student = (({ password, ...rest }) => rest)(student);
    return res.json({
      student: {
        ...student,
      },
    });
  } catch (error) {
    res.status(500).json({ message: "Error logging in", error: error.message });
  }
};

exports.logoutStudent = (req, res) => {
  res.json({ message: "Logged out successfully" });
};

exports.getPendingVerificationStudents = async (req, res) => {
  try {
    const page = parseInt(req.query.page) || 1;
    const limit = parseInt(req.query.limit) || 10;
    const skip = (page - 1) * limit;

    const students = await Student.find({ isVerified: false })
      .sort({ name: 1 })
      .skip(skip)
      .limit(limit);

    const totalStudents = await Student.countDocuments({ isVerified: false });

    res.json({
      pendingStudents: students,
      totalPages: Math.ceil(totalStudents / limit),
      currentPage: page,
    });
  } catch (error) {
    res.status(500).json({
      message: "Error fetching pending verification students",
      error: error.message,
    });
  }
};

exports.verifyStudent = async (req, res) => {
  try {
    const { studentId } = req.params;
    const { isAccepted } = req.body;

    const student = await Student.findById(studentId);
    if (!student) {
      return res.status(404).json({ message: "Student not found" });
    }
    if (student.isVerified) {
      return res.status(200).json({ message: "Student already verified" });
    }
    if (!isAccepted) {
      await Student.deleteOne({ _id: studentId });
      return res.json({ message: "Student registration rejected and removed" });
    } else {
      student.isVerified = true;
      await student.save();
      res.json({ message: "Student verified successfully" });
    }
  } catch (error) {
    res
      .status(500)
      .json({ message: "Error verifying student", error: error.message });
  }
};

exports.saveSubscribedKeywords = async (req, res) => {
  try {
    const { email, role } = req.user;
    if (role !== "student") {
      return res
        .status(403)
        .json({ message: "Only students can save subscribed keywords" });
    }

    const { keywords } = req.body;
    if (!Array.isArray(keywords) || keywords.length === 0) {
      return res.status(400).json({ message: "Invalid keywords" });
    }

    const student = await Student.findOne({ email });
    if (!student) {
      return res.status(404).json({ message: "Student not found" });
    }

    student.subscribed_keywords = keywords;
    await student.save();

    res.json({ message: "Subscribed keywords saved successfully" });
  } catch (error) {
    res.status(500).json({
      message: "Error saving subscribed keywords",
      error: error.message,
    });
  }
};

exports.getSearchedStudents = async (req, res) => {
  try {
    const { email, role } = req.user;
    if (role !== "college") {
      return res
        .status(403)
        .json({ message: "Only colleges can search for students" });
    }

    const college = await College.findOne({ email });
    if (!college) {
      return res.status(404).json({ message: "College not found" });
    }

    const { searchTerm } = req.query;
    if (!searchTerm) {
      return res.status(400).json({ message: "Search term is required" });
    }

    let students = await Student.find({
      college: college._id,
      name: { $regex: searchTerm, $options: "i" },
    })
      .select("name email _id isBlocked isVerified")
      .lean();

    students = students.map(
      ({ password, subscribed_keywords, ...rest }) => rest
    );

    res.json(students);
  } catch (error) {
    res
      .status(500)
      .json({ message: "Error searching for students", error: error.message });
  }
};

exports.getSearchedStudentsForCollege = async (req, res) => {
  try {
    const { email, role } = req.user;
    if (role !== "college") {
      return res
        .status(403)
        .json({ message: "Only colleges can search for students" });
    }

    const { studentId } = req.params;
    if (!studentId) {
      return res.status(400).json({ message: "Student ID is required" });
    }

    let student = await Student.findById(studentId).lean();
    student = (({ password, ...rest }) => rest)(student);

    if (!student) {
      return res.status(404).json({ message: "Student not found" });
    }

    const sinceDate = new Date(Date.now() - 30 * 24 * 60 * 60 * 1000);
    const objectIdThreshold = mongoose.Types.ObjectId.createFromTime(
      Math.floor(sinceDate.getTime() / 1000)
    );

    const total_logins = await LoginHistory.countDocuments({
      role: "student",
      student: student._id,
      _id: { $gt: objectIdThreshold },
    });

    const total_job_clicks = await JobClick.countDocuments({
      role: "student",
      studentId: student._id,
      _id: { $gt: objectIdThreshold },
    });

    const total_profile_views = await ProfileClick.countDocuments({
      role: "student",
      studentId: student._id,
      _id: { $gt: objectIdThreshold },
    });

    res.json({
      ...student,
      stats: { total_logins, total_job_clicks, total_profile_views },
    });
  } catch (error) {
    res
      .status(500)
      .json({ message: "Error searching for students", error: error.message });
  }
};

exports.blockStudent = async (req, res) => {
  try {
    const { studentId } = req.params;
    const { email, role } = req.user;
    if (role !== "college") {
      return res
        .status(403)
        .json({ message: "Only colleges can block students" });
    }
    const student = await Student.findById(studentId);
    if (!student) {
      return res.status(404).json({ message: "Student not found" });
    }
    student.isBlocked = true;
    await student.save();
    res.json({ message: "Student blocked successfully" });
  } catch (error) {
    res
      .status(500)
      .json({ message: "Error blocking student", error: error.message });
  }
};

exports.unblockStudent = async (req, res) => {
  try {
    const { studentId } = req.params;
    const { email, role } = req.user;
    if (role !== "college") {
      return res
        .status(403)
        .json({ message: "Only colleges can unblock students" });
    }
    const student = await Student.findById(studentId);
    if (!student) {
      return res.status(404).json({ message: "Student not found" });
    }
    student.isBlocked = false;
    await student.save();
    res.json({ message: "Student unblocked successfully" });
  } catch (error) {
    res
      .status(500)
      .json({ message: "Error unblocking student", error: error.message });
  }
};

exports.updateStudentDetails = async (req, res) => {
  try {
    const { studentId } = req.params;
    const student = await Student.findById(studentId);
    if (!student) {
      return res.status(404).json({ message: "Student not found" });
    }
    Object.assign(student, req.body);
    await student.save();
    res.json({ message: "Student details updated successfully", student });
  } catch (error) {
    res
      .status(500)
      .json({
        message: "Error updating student details",
        error: error.message,
      });
  }
};

exports.saveLinkedInCredentials = async (req, res) => {
  try {
    const { email, role } = req.user;
    if (role !== "student") {
      return res
        .status(403)
        .json({ message: "Only students can save LinkedIn credentials" });
    }

    const { username, password } = req.body;
    if (!username || !password) {
      return res
        .status(400)
        .json({ message: "Username and password are required" });
    }

    // Save the LinkedIn credentials
    const student = await Student.findOne({ email });

    const creds = await LinkedInCreds.findOneAndUpdate(
      { student: student._id },
      { username, password },
      { new: true, upsert: true }
    );

    // Decrypt to verify (optional)
    // const decryptedUsername = decryptAES(
    //   username.cipher,
    //   username.iv,
    //   process.env.AES_ENCRYPTION_KEY,
    //   username.authTag
    // );
    // const decryptedPassword = decryptAES(
    //   password.cipher,
    //   password.iv,
    //   process.env.AES_ENCRYPTION_KEY,
    //   password.authTag
    // );
    // console.log("Decrypted Username:", decryptedUsername);
    // console.log("Decrypted Password:", decryptedPassword);

    res.json({
      message: "LinkedIn credentials saved successfully",
      updated_at: creds.updatedAt,
    });
  } catch (error) {
    res
      .status(500)
      .json({
        message: "Error saving LinkedIn credentials",
        error: error.message,
      });
  }
};

exports.getLinkedInCredentials = async (req, res) => {
  try {
    const { email, role } = req.user;
    if (role !== "student") {
      return res
        .status(403)
        .json({ message: "Only students can get LinkedIn credentials" });
    }

    const student = await Student.findOne({ email });
    if (!student) {
      return res.status(404).json({ message: "Student not found" });
    }

    const creds = await LinkedInCreds.findOne({ student: student._id });
    if (!creds) {
      return res.status(404).json({ message: "No LinkedIn credentials found" });
    }

    res.json({ updated_at: creds.updatedAt });
  } catch (error) {
    res
      .status(500)
      .json({
        message: "Error fetching LinkedIn credentials",
        error: error.message,
      });
  }
};
