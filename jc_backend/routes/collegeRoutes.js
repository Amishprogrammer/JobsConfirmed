const express = require("express");
const router = express.Router();
const {
  getCollegeNames,
  registerCollege,
  loginCollege,
  logoutCollege,
} = require("../controllers/collegeController");

router.get("/getCollegeNames", getCollegeNames);
router.post("/register", registerCollege);
router.post("/login", loginCollege);
router.post("/logout", logoutCollege);
module.exports = router;
