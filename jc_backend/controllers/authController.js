const Student = require("../models/Student");
const College = require("../models/College");
const User = require("../models/User");
const bcrypt = require("bcryptjs");
const jwt = require("jsonwebtoken");
const LoginHistory = require("../models/LoginHistory");

const JWT_TTL_HOURS = 12;
const MAX_FAILED_ATTEMPTS = 8;
const LOCKOUT_MINUTES = 15;

function buildCookieOptions() {
  const isProd = process.env.NODE_ENV === "production";
  return {
    httpOnly: true,
    secure: isProd,
    sameSite: isProd ? "strict" : "lax",
    maxAge: JWT_TTL_HOURS * 60 * 60 * 1000,
    path: "/",
  };
}

function decodeClientPassword(value) {
  if (typeof value !== "string") return "";
  try {
    return Buffer.from(value, "base64").toString("utf-8");
  } catch (_) {
    return value;
  }
}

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
    const { email, password, location, deviceInfo } = req.body || {};
    if (!email || !password) {
      return res.status(400).json({ message: "Invalid credentials" });
    }

    const user = await User.findOne({ email: String(email).toLowerCase().trim() });
    if (!user) {
      return res.status(400).json({ message: "Invalid credentials" });
    }

    if (user.lockedUntil && user.lockedUntil > new Date()) {
      const minutes = Math.ceil((user.lockedUntil - new Date()) / 60000);
      return res.status(429).json({
        message: `Account temporarily locked. Try again in ${minutes} minute(s).`,
      });
    }

    if (!user.isVerified) {
      return res.status(403).json({ message: "Your account is not verified" });
    }

    if (user.isBlocked) {
      return res.status(403).json({ message: "Your account is blocked" });
    }

    const decodedPassword = decodeClientPassword(password);
    const isMatch = await bcrypt.compare(decodedPassword, user.password);
    if (!isMatch) {
      user.failedLoginAttempts = (user.failedLoginAttempts || 0) + 1;
      if (user.failedLoginAttempts >= MAX_FAILED_ATTEMPTS) {
        user.lockedUntil = new Date(Date.now() + LOCKOUT_MINUTES * 60 * 1000);
        user.failedLoginAttempts = 0;
      }
      await user.save();
      return res.status(400).json({ message: "Invalid credentials" });
    }

    const token = jwt.sign(
      {
        id: user._id,
        role: user.role,
        email: user.email,
        permissions: user.permissions || [],
      },
      process.env.JWT_SECRET,
      { expiresIn: `${JWT_TTL_HOURS}h` }
    );

    LoginHistory.create({
      userAgent: deviceInfo?.userAgent || "",
      platform: deviceInfo?.platform || "",
      language: deviceInfo?.language || "",
      screenWidth: deviceInfo?.screenWidth || 0,
      screenHeight: deviceInfo?.screenHeight || 0,
      timezone: deviceInfo?.timezone || "",
      isMobile: deviceInfo?.isMobile || false,
      latitude: location?.latitude,
      longitude: location?.longitude,
      role: user.role,
      user: user._id,
      college: user.college,
    }).catch((err) => console.error("[login-history]", err.message));

    let userDetails = {};
    if (user.role === "student") {
      userDetails = await Student.findOne({ user: user._id });
      if (!userDetails) {
        return res.status(404).json({ message: "Student profile not found" });
      }
    } else if (user.role === "college") {
      userDetails = await College.findOne({ _id: user.college });
      if (!userDetails) {
        return res.status(404).json({ message: "College profile not found" });
      }
    } else if (user.role === "admin") {
      userDetails = { name: user.name };
    }

    user.forceLogout = false;
    user.failedLoginAttempts = 0;
    user.lockedUntil = undefined;
    user.lastLoginAt = new Date();
    await user.save();

    res.cookie("jc_token", token, buildCookieOptions());

    res.json({
      message: "Login successful",
      user: {
        name: userDetails.name,
        email: user.email,
        role: user.role,
        token,
        college: user.college,
        permissions: user.permissions || [],
      },
    });
  } catch (error) {
    res.status(500).json({ message: "Error logging in", error: error.message });
  }
};

exports.userLogout = async (req, res) => {
  res.clearCookie("jc_token", { path: "/" });
  res.json({ message: "Logged out successfully" });
};