const express = require("express");
const { createJobAlert, getJobAlerts } = require("../controllers/jobAlertController");
const router = express.Router();

router.post("/", createJobAlert);
router.get("/", getJobAlerts);

module.exports = router;
