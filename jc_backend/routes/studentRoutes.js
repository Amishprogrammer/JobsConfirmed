const express = require("express");
const router = express.Router();
const {
  registerStudent,
  getStudents,
  loginStudent,
} = require("../controllers/studentController");

// Register student
router.post("/register", registerStudent);

// Login student
router.post("/login", loginStudent);

// Get all students
router.get("/", getStudents);

module.exports = router;
