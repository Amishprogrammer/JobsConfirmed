const mongoose = require("mongoose");
const User = require("../models/User");
const jwt = require("jsonwebtoken");
const { name } = require("ejs");
const bcrypt = require("bcryptjs");
const {
  sendAccountVerificationEmail,
  sendWelcomeEmail,
} = require("../service/emailService");
const Permission = require("../models/Permission");
const { ensureSameCollege } = require("../middleware/ownership");

function generateTempPassword(length = 12) {
  const lower = "abcdefghjkmnopqrstuvwxyz";
  const upper = "ABCDEFGHJKMNOPQRSTUVWXYZ";
  const digits = "0123456789";
  const specials = "@#$%^&*";

  // Ensure at least one of each type
  const all = lower + upper + digits + specials;
  let password =
    lower[Math.floor(Math.random() * lower.length)] +
    upper[Math.floor(Math.random() * upper.length)] +
    digits[Math.floor(Math.random() * digits.length)] +
    specials[Math.floor(Math.random() * specials.length)];

  // Fill remaining characters
  for (let i = password.length; i < length; i++) {
    password += all[Math.floor(Math.random() * all.length)];
  }

  // Shuffle to avoid predictable order
  password = password
    .split("")
    .sort(() => 0.5 - Math.random())
    .join("");

  return password;
}

exports.getUserAccountDetails = async (req, res) => {
  try {
    const { token } = req.params;
    if (!token) {
      return res.status(400).json({ message: "Token is required" });
    }

    let userEmail = "";
    let college_id = "";
    jwt.verify(token, process.env.JWT_SECRET, (err, decoded) => {
      if (err) {
        console.error("Token verification failed:", err.message);
        return res.status(400).json({ message: "Invalid or expired token" });
      }
      userEmail = decoded.email;
      college_id = decoded.college_id;
    });

    const user = await User.findOne({
      token: token,
      email: userEmail,
      college: new mongoose.Types.ObjectId(college_id),
    });
    if (!user) {
      return res
        .status(404)
        .json({ message: "User not found for given token" });
    }

    if (user.isVerified) {
      return res.status(400).json({ message: "Account already verified" });
    }

    res.json({ user: { name: user.name } });
  } catch (error) {
    console.error("Error fetching user details:", error.message);
    res.status(500).json({
      message: "Error fetching user details",
      error: error.message,
    });
  }
};

exports.verifyAccount = async (req, res) => {
  try {
    const { token } = req.body;
    if (!token) {
      return res.status(400).json({ message: "Token is required" });
    }

    let userEmail = "";
    let college_id = "";
    let tempPassword = "";
    jwt.verify(token, process.env.JWT_SECRET, (err, decoded) => {
      if (err) {
        console.error("Token verification failed:", err.message);
        return res.status(400).json({ message: "Invalid or expired token" });
      }
      userEmail = decoded.email;
      college_id = decoded.college_id;
      tempPassword = decoded.password;
    });

    const user = await User.findOne({
      token: token,
      email: userEmail,
      college: new mongoose.Types.ObjectId(college_id),
    });
    if (!user) {
      console.error("User not found for given token");
      return res.status(404).json({ message: "Invalid Token" });
    }

    user.isVerified = true;
    await user.save();

    await sendWelcomeEmail(userEmail, user.name, tempPassword);

    res.json({ message: "Account verified successfully" });
  } catch (error) {
    console.error("Error verifying account:", error.message);
    res
      .status(500)
      .json({ message: "Error verifying account", error: error.message });
  }
};

exports.getUsers = async (req, res) => {
  try {
    const { college_id } = req.params;
    if (!ensureSameCollege(req, college_id)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const { role } = req.query;
    const query = { college: new mongoose.Types.ObjectId(college_id) };
    if (role) {
      query.role = role;
    }
    const users = await User.find(query).select("-password");
    res.status(200).json({ users });
  } catch (error) {
    console.error("Error fetching admin users:", error);
    res.status(500).json({ message: "Server error" });
  }
};

exports.toggleBlockUser = async (req, res) => {
  try {
    const { user_id, college_id } = req.params;
    if (!ensureSameCollege(req, college_id)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const user = await User.findOne({
      _id: new mongoose.Types.ObjectId(user_id),
      college: new mongoose.Types.ObjectId(college_id),
    });
    if (!user) {
      return res.status(404).json({ message: "User not found" });
    }
    user.isBlocked = !user.isBlocked;
    await user.save();
    res.status(200).json({
      message: `User has been ${user.isBlocked ? "blocked" : "unblocked"}`,
    });
  } catch (error) {
    console.error("Error toggling block status:", error);
    res.status(500).json({ message: "Server error" });
  }
};

exports.registerUser = async (req, res) => {
  try {
    const { college_id } = req.params;
    if (!ensureSameCollege(req, college_id)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const { name, email } = req.body;
    const existingUser = await User.findOne({ email: email });
    if (existingUser) {
      return res
        .status(400)
        .json({ message: "User with this email already exists" });
    }
    const tempPassword = generateTempPassword();
    const hashedPassword = await bcrypt.hash(tempPassword, 10);
    const basicPermissions = await Permission.find({
      role: { $in: ["college", "all"] },
      type: { $in: ["basic"] },
    });
    const permissionKeys = basicPermissions.map((perm) => perm.key);
    const token = jwt.sign(
      { email: email, college_id: college_id, password: tempPassword },
      process.env.JWT_SECRET,
      { expiresIn: "7d" }
    );

    const newUser = new User({
      name,
      email,
      password: hashedPassword,
      role: "college",
      college: new mongoose.Types.ObjectId(college_id),
      isVerified: false,
      isBlocked: false,
      permissions: permissionKeys,
      token: token,
    });
    await newUser.save();
    const url = `${process.env.FRONTEND_URI}/verify-account?token=${token}`;
    await sendAccountVerificationEmail(email, name, url);
    res.status(201).json({ message: "User registered successfully" });
  } catch (error) {
    console.error("Error registering user:", error);
    res.status(500).json({ message: "Server error" });
  }
};

exports.resendInvitationEmail = async (req, res) => {
  try {
    const { user_id } = req.params;
    const user = await User.findById(user_id);
    if (!user) {
      return res.status(404).json({ message: "User not found" });
    }
    const url = `${process.env.FRONTEND_URI}/verify-account?token=${user.token}`;
    await sendAccountVerificationEmail(user.email, user.name, url);
    res.status(200).json({ message: "Invitation email resent successfully" });
  } catch (error) {
    console.error("Error resending invitation email:", error);
    res.status(500).json({ message: "Server error" });
  }
};

exports.deleteUser = async (req, res) => {
  try {
    const { user_id, college_id } = req.params;
    if (!ensureSameCollege(req, college_id)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const user = await User.findOneAndDelete({
      _id: new mongoose.Types.ObjectId(user_id),
      college: new mongoose.Types.ObjectId(college_id),
    });
    if (!user) {
      return res.status(404).json({ message: "User not found" });
    }
    res.status(200).json({ message: "User deleted successfully" });
  } catch (error) {
    console.error("Error deleting user:", error);
    res.status(500).json({ message: "Server error" });
  }
};

exports.updateUser = async (req, res) => {
  try {
    const { user_id, college_id } = req.params;
    if (!ensureSameCollege(req, college_id)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const { permissions, team_scope, isBlocked } = req.body;
    const user = await User.findOne({
      _id: new mongoose.Types.ObjectId(user_id),
      college: new mongoose.Types.ObjectId(college_id),
    });
    if (!user) {
      return res.status(404).json({ message: "User not found" });
    }

    const isAdmin = req.user.dbUser?.role === "admin";
    // Never let a non-admin edit an admin account (privilege protection).
    if (!isAdmin && user.role === "admin") {
      return res.status(403).json({ message: "Forbidden" });
    }
    // This endpoint never changes role — reject any attempt to escalate it.
    if (req.body.role !== undefined && req.body.role !== user.role) {
      return res.status(403).json({ message: "Cannot change user role" });
    }

    let mustLogout = false;
    if (Array.isArray(permissions)) {
      // A caller may not grant permissions beyond their own set (admins exempt).
      if (!isAdmin) {
        const ownPermissions = new Set(req.user.dbUser?.permissions || []);
        const disallowed = permissions.filter((p) => !ownPermissions.has(p));
        if (disallowed.length > 0) {
          return res.status(403).json({
            message: "Cannot grant permissions you do not have",
          });
        }
      }
      user.permissions = permissions;
      mustLogout = true;
    }
    if (Array.isArray(team_scope)) {
      user.team_scope = team_scope.map(
        (id) => new mongoose.Types.ObjectId(String(id))
      );
      mustLogout = true;
    }
    if (typeof isBlocked === "boolean") {
      user.isBlocked = isBlocked;
      if (isBlocked) mustLogout = true;
    }
    if (mustLogout) user.forceLogout = true;
    await user.save();
    res.status(200).json({ message: "User updated successfully" });
  } catch (error) {
    console.error("Error updating user:", error);
    res.status(500).json({ message: "Server error" });
  }
};

exports.changePassword = async (req, res) => {
  try {
    // Target account is derived strictly from the authenticated identity.
    // Body-supplied email/role/college_id are intentionally ignored to prevent
    // changing another account's password.
    const { currentPassword, password } = req.body;
    if (!currentPassword || !password) {
      return res
        .status(400)
        .json({ message: "Current and new passwords are required" });
    }

    // Passwords are base64-encoded by the client (matching this endpoint's
    // existing convention and login/registration decoding).
    const decodedCurrent = Buffer.from(currentPassword, "base64").toString(
      "utf-8"
    );
    const decodedNew = Buffer.from(password, "base64").toString("utf-8");

    const user = await User.findOne({ email: req.user.email });
    if (!user) {
      return res.status(404).json({ message: "User not found" });
    }

    const isMatch = await bcrypt.compare(decodedCurrent, user.password);
    if (!isMatch) {
      return res.status(400).json({ message: "Current password is incorrect" });
    }

    const hashedPassword = await bcrypt.hash(decodedNew, 10);
    user.password = hashedPassword;
    user.forceLogout = true;
    await user.save();
    res.status(200).json({ message: "Password changed successfully" });
  } catch (error) {
    console.error("Error changing password:", error);
    res.status(500).json({ message: "Server error" });
  }
};
