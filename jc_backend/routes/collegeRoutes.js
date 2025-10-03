const express = require("express");
const router = express.Router();
const {
  getCollegeNames,
  registerCollege,
  loginCollege,
  logoutCollege,
  getCollegeDetails,
  verifyCollege,
} = require("../controllers/collegeController");

router.get("/getCollegeNames", getCollegeNames);
router.get("/college-with-token/:token", getCollegeDetails);
router.post("/verify", verifyCollege);
router.post("/register", registerCollege);
router.post("/login", loginCollege);
router.post("/logout", logoutCollege);
module.exports = router;
