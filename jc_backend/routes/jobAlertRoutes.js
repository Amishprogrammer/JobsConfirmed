const express = require("express");
const {
  storeJobClick,
  getJobAlerts,
  bookmarkJobAlert,
  unBookmarkJobAlert
} = require("../controllers/jobAlertController");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

router.get("/:keywordId", validateAuth, getJobAlerts);
router.post("/:jobAlertId/click", validateAuth, storeJobClick);
router.post("/:jobAlertId/bookmark", validateAuth, bookmarkJobAlert);
router.post("/:jobAlertId/unbookmark", validateAuth, unBookmarkJobAlert);

module.exports = router;
