const express = require("express");
const {
  getAlertMetrics,
  getDailyLoginMetrics,
  getKeywordJobClicks,
  getBranchOverview,
  getPlacementFunnel,
  getBranchComparisonSeries,
  getCollegeSummary,
} = require("../controllers/metricController");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

router.get("/:keyword", validateAuth, getAlertMetrics);
router.get("/:collegeId/students/daily-logins", validateAuth, getDailyLoginMetrics);
router.get("/:collegeId/jobs/keyword-clicks", validateAuth, getKeywordJobClicks);
router.get("/:collegeId/branches/overview", validateAuth, getBranchOverview);
router.get("/:collegeId/branches/comparison", validateAuth, getBranchComparisonSeries);
router.get("/:collegeId/placement-funnel", validateAuth, getPlacementFunnel);
router.get("/:collegeId/summary", validateAuth, getCollegeSummary);

module.exports = router;
