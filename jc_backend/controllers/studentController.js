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
const Permission = require("../models/Permission");
const { ensureSameCollege } = require("../middleware/ownership");
const crypto = require("crypto");

// Fields a college/admin may edit on a Student via updateStudentDetails.
// Deliberately excludes user, college, subscribed_keywords and anything that
// could re-point ownership or escalate access.
const STUDENT_EDITABLE_FIELDS = [
  "name",
  "experience_level",
  "branch",
  "linkedin_url",
  "portfolio_url",
  "graduation_year",
  "resume_url",
  "comments",
  "placement_status",
  "placement_company",
  "placement_role",
  "placement_package_lpa",
  "placement_date",
];

// Server-side AES-256-GCM encryption for secrets at rest (LinkedIn credentials).
// The key is held only on the server (never shipped to clients) and is derived
// to a fixed 32 bytes so any sufficiently-strong env value works.
function getCredsKey() {
  const rawKey = process.env.LINKEDIN_CREDS_KEY || process.env.AES_ENCRYPTION_KEY;
  if (!rawKey) throw new Error("Server encryption key (LINKEDIN_CREDS_KEY) not configured");
  return crypto.createHash("sha256").update(String(rawKey)).digest();
}

function encryptAES(plaintext) {
  const key = getCredsKey();
  const iv = crypto.randomBytes(12);
  const cipher = crypto.createCipheriv("aes-256-gcm", key, iv);
  const encrypted = Buffer.concat([
    cipher.update(String(plaintext), "utf8"),
    cipher.final(),
  ]);
  return {
    cipher: encrypted.toString("base64"),
    iv: iv.toString("base64"),
    authTag: cipher.getAuthTag().toString("base64"),
  };
}

// AES Decryption — inverse of encryptAES; uses the same server-held, sha256-
// derived key (getCredsKey) so values written by encryptAES round-trip.
function decryptAES({ cipher, iv, authTag }) {
  if (!cipher || !iv || !authTag) {
    throw new Error("Missing one of the required AES parameters");
  }
  const key = getCredsKey();
  const decipher = crypto.createDecipheriv("aes-256-gcm", key, Buffer.from(iv, "base64"));
  decipher.setAuthTag(Buffer.from(authTag, "base64"));
  const decrypted = Buffer.concat([
    decipher.update(Buffer.from(cipher, "base64")),
    decipher.final(),
  ]);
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
    const decodedPassword = Buffer.from(password, 'base64').toString('utf-8');
    const hashedPassword = await bcrypt.hash(decodedPassword, 10);

    // Create Permission entries for the student
    const basicPermissions = await Permission.find({ role: { $in: ["student", "all"] }, type: "basic" });
    const permissionKeys = basicPermissions.map(perm => perm.key);

    // Create User entry
    const user = new User({
      name,
      email,
      password: hashedPassword,
      role: "student",
      college,
      permissions: permissionKeys,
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

exports.getStudentProfile = async (req, res) => {
  try {
    const { email, role } = req.user;
    if (role !== "student") {
      return res.status(403).json({ message: "Only accessible to students." });
    }
    
    const user = await User.findOne({ email });
    if (!user) {
      return res.status(404).json({ message: "User not found" });
    }

    let student = await Student.findOne({ user: user._id }).lean();
    if (!student) {
      return res.status(400).json({ message: "Invalid credentials" });
    }
    student = (({ password, ...rest }) => rest)(student);
    student.email = email;
    student.isVerified = user.isVerified;
    student.isBlocked = user.isBlocked;
    return res.json({
      student: {
        ...student,
      },
    });
  } catch (error) {
    res.status(500).json({ message: "Error logging in", error: error.message });
  }
};

exports.getPendingVerificationStudents = async (req, res) => {
  try {
    const page = parseInt(req.query.page) || 1;
    const limit = parseInt(req.query.limit) || 10;
    const skip = (page - 1) * limit;

    const role = req.user.role;
    if (role !== "college") {
      return res
        .status(403)
        .json({ message: "Only colleges can access this endpoint" });
    }

    const email = req.user.email;
    const user = await User.findOne({ email });

    const collegeId = user.college;

    const users = await User.find({ isVerified: false, college: collegeId, role: 'student' })
      .sort({ name: 1 })
      .skip(skip)
      .limit(limit);

    const userList = users.map(user => user._id);
    const userIdEmailMap = {};
    users.forEach(user => {
      userIdEmailMap[user._id.toString()] = user.email;
    });
    const students = await Student.find({ user: { $in: userList } }).lean();
    students.forEach(student => {
      student.email = userIdEmailMap[student.user.toString()];
    });
    const totalUsers = await User.countDocuments({ isVerified: false, college: collegeId, role: 'student' });

    res.json({
      pendingStudents: students,
      totalPages: Math.ceil(totalUsers / limit),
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
    if (!["college", "admin"].includes(req.user.role)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const { studentId } = req.params;
    const { isAccepted } = req.body;

    const student = await Student.findById(studentId);
    if (!student) {
      return res.status(404).json({ message: "Student not found" });
    }
    if (!ensureSameCollege(req, student.college)) {
      return res.status(403).json({ message: "Forbidden" });
    }

    const user = await User.findOne({ _id: student.user, role: "student" });
    if (!user) {
      return res.status(404).json({ message: "Associated user not found" });
    }

    if (user.isVerified) {
      return res.status(200).json({ message: "Student already verified" });
    }
    if (!isAccepted) {
      // Reject: remove both the user and the orphaned student profile.
      await user.deleteOne();
      await student.deleteOne();
      return res.json({ message: "Student registration rejected and removed" });
    } else {
      user.isVerified = true;
      await user.save();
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

    const user = await User.findOne({ email });
    if (!user) {
      return res.status(404).json({ message: "User not found" });
    }
    const student = await Student.findOne({ user: user._id });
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

    const user = await User.findOne({ email, role });
    if (!user) {
      return res.status(404).json({
        message: `User with email ${email} not found or role mismatch.`,
      });
    }

    const { searchTerm } = req.query;
    if (!searchTerm) {
      return res.status(400).json({ message: "Search term is required" });
    }

    let students = await Student.find({
      college: user.college,
      name: { $regex: searchTerm, $options: "i" },
    })
      .select("name user _id")
      .lean();
    const userIds = students.map((student) => student.user);
    const users = await User.find({ _id: { $in: userIds } }).select("email isVerified isBlocked");
    const userIdEmailMap = {};
    users.forEach((user) => {
      userIdEmailMap[user._id.toString()] = {
        email: user.email,
        isVerified: user.isVerified,
        isBlocked: user.isBlocked,
      };
    });
    students.forEach((student) => {
      student.email = userIdEmailMap[student.user.toString()].email;
      student.isVerified = userIdEmailMap[student.user.toString()].isVerified;
      student.isBlocked = userIdEmailMap[student.user.toString()].isBlocked;
    });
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
    if (!student) {
      return res.status(404).json({ message: "Student not found" });
    }
    if (!ensureSameCollege(req, student.college)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    student = (({ password, ...rest }) => rest)(student);

    const sinceDate = new Date(Date.now() - 30 * 24 * 60 * 60 * 1000);
    const objectIdThreshold = mongoose.Types.ObjectId.createFromTime(
      Math.floor(sinceDate.getTime() / 1000)
    );

    const total_logins = await LoginHistory.countDocuments({
      user: student.user,
      _id: { $gt: objectIdThreshold },
    });

    // Clicks are append-only and carry their event time in clickedAt.
    const total_job_clicks = await JobClick.countDocuments({
      user: student.user,
      clickedAt: { $gte: sinceDate },
    });

    const total_profile_views = await ProfileClick.countDocuments({
      user: student.user,
      clickedAt: { $gte: sinceDate },
    });

    const user = await User.findOne({ _id: student.user });
    student.email = user.email;
    student.isVerified = user.isVerified;
    student.isBlocked = user.isBlocked;
    student.permissions = user.permissions;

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

exports.updateStudentDetails = async (req, res) => {
  try {
    if (!["college", "admin"].includes(req.user.role)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const { studentId } = req.params;
    const student = await Student.findById(studentId);
    if (!student) {
      return res.status(404).json({ message: "Student not found" });
    }
    if (!ensureSameCollege(req, student.college)) {
      return res.status(403).json({ message: "Forbidden" });
    }

    // Whitelist editable fields only — never mass-assign req.body (which could
    // re-point `user`/`college` or inject other fields). `permissions` is
    // intentionally NOT settable here; it is managed via the user/permission flow.
    const { email } = req.body;
    for (const field of STUDENT_EDITABLE_FIELDS) {
      if (req.body[field] !== undefined) student[field] = req.body[field];
    }
    await student.save();

    const user = await User.findOne({ _id: student.user });
    if (user) {
      if (email && user.email !== email) user.email = email;
      if (req.body.name && user.name !== req.body.name) user.name = req.body.name;
      await user.save();
    }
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
    const user = await User.findOne({ email });
    if (!user) {
      return res.status(404).json({ message: "User not found" });
    }
    const student = await Student.findOne({ user: user._id });

    // Encrypt at rest server-side. The client now sends plaintext over TLS; the
    // symmetric key never leaves the server (the old client-side scheme required
    // shipping the key to the browser, which exposed it to every logged-in user).
    const creds = await LinkedInCreds.findOneAndUpdate(
      { student: student._id },
      { username: encryptAES(username), password: encryptAES(password) },
      { new: true, upsert: true }
    );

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
    const user = await User.findOne({ email });
    if (!user) {
      return res.status(404).json({ message: "User not found" });
    }
    const student = await Student.findOne({ user: user._id });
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
