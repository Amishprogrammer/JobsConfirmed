const express = require("express");
const router = express.Router();
const {
  getCollegeNames,
  registerCollege,
  loginCollege,
  logoutCollege,
  getCollegeDetails,
  verifyCollege,
  getHomeContent,
  saveHomeContent,
} = require("../controllers/collegeController");
const validateAuth = require("../middleware/authMiddleware");

router.get("/getCollegeNames", getCollegeNames);
router.get("/college-with-token/:token", getCollegeDetails);
router.post("/verify", verifyCollege);
router.post("/register", registerCollege);
router.post("/login", loginCollege);
router.post("/logout", logoutCollege);
router.get("/:email/get-home-content", validateAuth, getHomeContent);
router.post("/:email/save-home-content", validateAuth, saveHomeContent);
module.exports = router;
