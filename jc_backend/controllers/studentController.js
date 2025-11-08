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
    const { studentId } = req.params;
    const { isAccepted } = req.body;

    const student = await Student.findById(studentId);
    if (!student) {
      return res.status(404).json({ message: "Student not found" });
    }

    const user = await User.findOne({ _id: student.user, role: "student" });
    if (!user) {
      return res.status(404).json({ message: "Associated user not found" });
    }

    if (user.isVerified) {
      return res.status(200).json({ message: "Student already verified" });
    }
    if (!isAccepted) {
      await user.deleteOne({ _id: student.user });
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
    student = (({ password, ...rest }) => rest)(student);

    if (!student) {
      return res.status(404).json({ message: "Student not found" });
    }

    const sinceDate = new Date(Date.now() - 30 * 24 * 60 * 60 * 1000);
    const objectIdThreshold = mongoose.Types.ObjectId.createFromTime(
      Math.floor(sinceDate.getTime() / 1000)
    );

    const total_logins = await LoginHistory.countDocuments({
      user: student.user,
      _id: { $gt: objectIdThreshold },
    });

    const total_job_clicks = await JobClick.countDocuments({
      user: student.user,
      _id: { $gt: objectIdThreshold },
    });

    const total_profile_views = await ProfileClick.countDocuments({
      user: student.user,
      _id: { $gt: objectIdThreshold },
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

    const user = await User.findOne({ _id: student.user });
    if (!user) {
      return res.status(404).json({ message: "User not found" });
    }

    user.isBlocked = true;
    await user.save();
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
    const user = await User.findOne({ _id: student.user });
    if (!user) {
      return res.status(404).json({ message: "User not found" });
    }
    user.isBlocked = false;
    await user.save();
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
    const { email, permissions, ...remainingBody } = req.body;
    Object.assign(student, remainingBody);
    await student.save();
    const user = await User.findOne({ _id: student.user });
    if (user){
      if(email && user.email !== email)
        user.email = email;
      
      if(remainingBody.name && user.name !== remainingBody.name)
        user.name = remainingBody.name;

      if(permissions && user.permissions !== permissions)
        user.permissions = permissions;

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
