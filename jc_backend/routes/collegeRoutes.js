const express = require("express");
const router = express.Router();
const {
  getCollegeNames,
  registerCollege,
  getHomeContent,
  saveHomeContent,
} = require("../controllers/collegeController");
const validateAuth = require("../middleware/authMiddleware");

router.get("/getCollegeNames", getCollegeNames);
router.post("/register", registerCollege);
router.get("/:college_id/get-home-content", validateAuth, getHomeContent);
router.post("/:college_id/save-home-content", validateAuth, saveHomeContent);
module.exports = router;
