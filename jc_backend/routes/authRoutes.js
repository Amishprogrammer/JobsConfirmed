const express = require("express");
const router = express.Router();
const { validateAuth, userLogin, userLogout } = require("../controllers/authController");
const authMiddleware = require("../middleware/authMiddleware");

router.get("/validate", authMiddleware, validateAuth);
router.post("/login", userLogin);
router.post("/logout", userLogout);

module.exports = router;
