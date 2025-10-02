const express = require("express");
const router = express.Router();
const { validateAuth } = require("../controllers/authController");
const authMiddleware = require("../middleware/authMiddleware");

router.get("/validate", authMiddleware, validateAuth);

module.exports = router;
