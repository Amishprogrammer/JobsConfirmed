const express = require("express");
const router = express.Router();

const {
  createKeyword,
  getKeywordsByCollege,
  getSubscribedKeywordsByStudent,
  getUnsubscribedKeywordsByStudent,
} = require("../controllers/keywordController");
const validateAuth = require("../middleware/authMiddleware");

router.post("/add", validateAuth, createKeyword);
router.get("/:collegeId", validateAuth, getKeywordsByCollege);
router.get(
  "/:collegeId/subscribed",
  validateAuth,
  getSubscribedKeywordsByStudent
);
router.get(
  "/:collegeId/unsubscribed",
  validateAuth,
  getUnsubscribedKeywordsByStudent
);

module.exports = router;
