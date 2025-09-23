const express = require("express");
const router = express.Router();
const { getCollegeNames } = require("../controllers/collegeController");

router.get("/getCollegeNames", getCollegeNames);

module.exports = router;
