const express = require("express");
const router = express.Router();
const {
  registerStudent,
  getStudents,
  loginStudent,
  logoutStudent,
} = require("../controllers/studentController");

router.post("/register", registerStudent);
router.post("/login", loginStudent);
router.post("/logout", logoutStudent);

module.exports = router;
