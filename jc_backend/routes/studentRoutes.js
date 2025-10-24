const express = require("express");
const router = express.Router();
const validateAuth = require("../middleware/authMiddleware");
const {
  getStudentProfile,
  registerStudent,
  loginStudent,
  logoutStudent,
  getPendingVerificationStudents,
  verifyStudent,
  saveSubscribedKeywords,
  getSearchedStudents,
  getSearchedStudentsForCollege,
  blockStudent,
  unblockStudent,
  updateStudentDetails,
  saveLinkedInCredentials,
  getLinkedInCredentials,
} = require("../controllers/studentController");

router.get("/", validateAuth, getStudentProfile);
router.post("/register", registerStudent);
router.post("/login", loginStudent);
router.post("/logout", logoutStudent);
router.get("/pending-verification", validateAuth, getPendingVerificationStudents);
router.post("/:studentId/verify", validateAuth, verifyStudent);
router.post("/save-subscribed-keywords", validateAuth, saveSubscribedKeywords);
router.get("/search", validateAuth, getSearchedStudents);
router.get("/college-search/:studentId", validateAuth, getSearchedStudentsForCollege);
router.patch("/block/:studentId", validateAuth, blockStudent);
router.patch("/unblock/:studentId", validateAuth, unblockStudent);
router.patch("/:studentId", validateAuth, updateStudentDetails);
router.get("/linkedin/credentials", validateAuth, getLinkedInCredentials);
router.post("/linkedin/credentials", validateAuth, saveLinkedInCredentials);
module.exports = router;
