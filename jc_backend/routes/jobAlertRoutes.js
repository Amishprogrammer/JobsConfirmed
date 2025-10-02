const express = require("express");
const { createJobAlert, getJobAlerts } = require("../controllers/jobAlertController");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

router.post("/", createJobAlert);
router.get("/:keywordId", validateAuth, getJobAlerts);

module.exports = router;
