const express = require("express");
const { storeJobClick , getJobAlerts } = require("../controllers/jobAlertController");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

router.get("/:keywordId", validateAuth, getJobAlerts);
router.post("/:jobAlertId/click", validateAuth, storeJobClick);

module.exports = router;
