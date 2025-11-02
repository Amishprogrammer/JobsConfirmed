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
router.post("/:jobAlert/click", validateAuth, storeJobClick);
router.post("/:jobAlert/bookmark", validateAuth, bookmarkJobAlert);
router.post("/:jobAlert/unbookmark", validateAuth, unBookmarkJobAlert);

module.exports = router;
