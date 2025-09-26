const express = require("express");
const router = express.Router();
const {
  getCollegeNames,
  registerCollege,
} = require("../controllers/collegeController");

router.get("/getCollegeNames", getCollegeNames);
router.post("/register", registerCollege);

module.exports = router;
