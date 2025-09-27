const jwt = require("jsonwebtoken");

function authMiddleware(req, res, next) {
  let token = req.headers.authorization?.split(" ")[1];
  console.log("Authorization header:", req.headers.authorization);
  console.log("Token:", token);
  if (!token) return res.status(401).json({ message: "No token, authorization denied" });

  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    req.user = decoded;
    next();
  } catch (err) {
    res.status(403).json({ message: "Invalid token" });
  }
}

module.exports = authMiddleware;
