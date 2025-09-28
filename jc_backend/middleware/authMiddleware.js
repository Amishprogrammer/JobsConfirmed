const jwt = require("jsonwebtoken");

function authMiddleware(req, res, next) {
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
    next();
  } catch (err) {
    res.status(403).json({ message: "Invalid token" });
  }
}

module.exports = authMiddleware;
