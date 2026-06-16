const jwt = require("jsonwebtoken");
const User = require("../models/User");

async function authMiddleware(req, res, next) {
  const bearerToken = req.headers.authorization?.split(" ")[1];
  const cookieToken = req.cookies?.jc_token;
  const token = bearerToken || cookieToken;

  if (!token) {
    return res.status(401).json({ message: "No token, authorization denied" });
  }

  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    req.user = decoded;

    if (req.headers.key) {
      try {
        const claimed = JSON.parse(req.headers.key);
        if (claimed.email && claimed.email !== decoded.email) {
          return res.status(403).json({ message: "Invalid token" });
        }
      } catch (_) {
        // Malformed Key header is ignored — the JWT itself is the source of truth.
      }
    }

    const user = await User.findOne({ email: decoded.email }).select(
      "forceLogout isBlocked role permissions college"
    );
    if (!user) return res.status(404).json({ message: "User not found" });
    if (user.isBlocked) {
      return res.status(403).json({ message: "Account is blocked" });
    }
    if (user.forceLogout) {
      return res.status(403).json({
        message:
          "You have been logged out due to account changes. Please login again.",
      });
    }

    req.user.dbUser = user;
    return next();
  } catch (err) {
    return res.status(403).json({ message: "Invalid token" });
  }
}

function requireRole(...roles) {
  return (req, res, next) => {
    if (!req.user || !roles.includes(req.user.role)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    return next();
  };
}

function requirePermission(...permissionKeys) {
  return (req, res, next) => {
    const perms = req.user?.permissions || [];
    const ok = permissionKeys.every((k) => perms.includes(k));
    if (!ok) {
      return res.status(403).json({ message: "Missing required permission" });
    }
    return next();
  };
}

module.exports = authMiddleware;
module.exports.requireRole = requireRole;
module.exports.requirePermission = requirePermission;
