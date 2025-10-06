const express = require("express");
const router = express.Router();
const validateAuth = require("../middleware/authMiddleware");
const {
  registerStudent,
  loginStudent,
  logoutStudent,
  getPendingVerificationStudents,
  verifyStudent,
  saveSubscribedKeywords,
  getSearchedStudents
} = require("../controllers/studentController");

router.post("/register", registerStudent);
router.post("/login", loginStudent);
router.post("/logout", logoutStudent);
router.get("/pending-verification", validateAuth, getPendingVerificationStudents);
router.post("/:studentId/verify", validateAuth, verifyStudent);
router.post("/save-subscribed-keywords", validateAuth, saveSubscribedKeywords);
router.get("/search", validateAuth, getSearchedStudents);

module.exports = router;
