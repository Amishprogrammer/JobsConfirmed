const Student = require("../models/Student");
const College = require("../models/College");
const User = require("../models/User");
const bcrypt = require("bcryptjs");
const jwt = require("jsonwebtoken");
const LoginHistory = require("../models/LoginHistory");

exports.validateAuth = (req, res) => {
  res.json({
    message: "Authenticated",
    user: {
      id: req.user.id,
      role: req.user.role,
      email: req.user.email,
      permissions: req.user.permissions,
    },
  });
};

exports.userLogin = async (req, res) => {
  try {
      const { email, password, location, deviceInfo } = req.body;
      const user = await User.findOne({ email });
      if (!user) {
        return res.status(400).json({ message: "Invalid credentials" });
      }
  
      if (!user.isVerified) {
        return res.status(403).json({ message: "Your account is not verified" });
      }
  
      if (user.isBlocked) {
        return res.status(403).json({ message: "Your account is blocked" });
      }

      const decodedPassword = Buffer.from(password, 'base64').toString('utf-8');
      const isMatch = await bcrypt.compare(decodedPassword, user.password);
      if (!isMatch) {
        return res.status(400).json({ message: "Invalid credentials" });
      }
  
      const token = jwt.sign(
        { id: user._id, role: user.role, email: user.email, permissions: user.permissions || [] },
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
        role: user.role,
        user: user._id,
        college: user.college,
      });

      let userDetails = {};
      if (user.role === "student") {
        userDetails = await Student.findOne({ user: user._id });
        if (!userDetails) {
          return res.status(404).json({ message: "Student profile not found" });
        }
      }
      else if (user.role === "college") {
        userDetails = await College.findOne({ _id: user.college });
        if (!userDetails) {
          return res.status(404).json({ message: "College profile not found" });
        }
      }
      user.forceLogout = false;
      await user.save();
      res.json({
        message: "Login successful",
        user: {
          name: userDetails.name,
          email: user.email,
          role: user.role,
          token: token,
          college: user.college,
          permissions: user.permissions || [],
        },
      });
    } catch (error) {
      res.status(500).json({ message: "Error logging in", error: error.message });
    }
};

exports.userLogout = async (req, res) => {
  res.json({ message: "Logged out successfully" });
};