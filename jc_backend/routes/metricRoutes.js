const express = require("express");
const {
  getAlertMetrics,
  getDailyLoginMetrics,
  getKeywordJobClicks,
} = require("../controllers/metricController");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

router.get("/:keyword", validateAuth, getAlertMetrics);
router.get("/students/daily-logins", validateAuth, getDailyLoginMetrics);
router.get("/jobs/keyword-clicks", validateAuth, getKeywordJobClicks);
module.exports = router;
