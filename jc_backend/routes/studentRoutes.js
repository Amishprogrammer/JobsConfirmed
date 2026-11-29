const express = require("express");
const router = express.Router();
const validateAuth = require("../middleware/authMiddleware");
const {
  getStudentProfile,
  registerStudent,
  getPendingVerificationStudents,
  verifyStudent,
  saveSubscribedKeywords,
  getSearchedStudents,
  getSearchedStudentsForCollege,
  updateStudentDetails,
  saveLinkedInCredentials,
  getLinkedInCredentials,
} = require("../controllers/studentController");

router.get("/", validateAuth, getStudentProfile);
router.post("/register", registerStudent);
router.get("/pending-verification", validateAuth, getPendingVerificationStudents);
router.post("/:studentId/verify", validateAuth, verifyStudent);
router.post("/save-subscribed-keywords", validateAuth, saveSubscribedKeywords);
router.get("/search", validateAuth, getSearchedStudents);
router.get("/college-search/:studentId", validateAuth, getSearchedStudentsForCollege);
router.patch("/:studentId", validateAuth, updateStudentDetails);
// DEPRECATED (2026-09-20) -- both handlers now return 410 Gone without
// touching the database; see studentController.js's note above them.
// Kept mounted so any stale caller gets a clear message instead of a 404.
router.get("/linkedin/credentials", validateAuth, getLinkedInCredentials);
router.post("/linkedin/credentials", validateAuth, saveLinkedInCredentials);
module.exports = router;
