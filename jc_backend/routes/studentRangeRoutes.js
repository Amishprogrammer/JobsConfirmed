const express = require("express");
const router = express.Router();
const { getStudentRanges } = require("../controllers/studentRangeController");

router.get("/", getStudentRanges);

module.exports = router;
