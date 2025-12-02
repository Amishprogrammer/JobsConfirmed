const jwt = require("jsonwebtoken");
const User = require("../models/User");

async function authMiddleware(req, res, next) {
  let token = req.headers.authorization?.split(" ")[1];

  if (!token)
    return res.status(401).json({ message: "No token, authorization denied" });

  data = JSON.parse(req.headers.key);
  let email = data.email;
  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    req.user = decoded;
    const tokenEmail = decoded.email;
    if (tokenEmail !== email) {
      throw new Error("Invalid token");
    }
    // ✅ Check if user has forceLogout flag
    const user = await User.findOne({ email: decoded.email });
    if (!user) return res.status(404).json({ message: "User not found" });

    if (user.forceLogout) {
      return res
        .status(403)
        .json({
          message:
            "You have been logged out due to account changes. Please login again.",
        });
    }
    next();
  } catch (err) {
    res.status(403).json({ message: "Invalid token" });
  }
}

module.exports = authMiddleware;
