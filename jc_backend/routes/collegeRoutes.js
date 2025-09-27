const express = require("express");
const router = express.Router();
const {
  getCollegeNames,
  registerCollege,
  loginCollege,
} = require("../controllers/collegeController");

router.get("/getCollegeNames", getCollegeNames);
router.post("/register", registerCollege);
router.post("/login", loginCollege);
module.exports = router;
