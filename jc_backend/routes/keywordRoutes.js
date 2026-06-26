const express = require("express");
const router = express.Router();

const {
  createKeyword,
  getKeywordsByCollege,
  getSubscribedKeywordsByStudent,
  getUnsubscribedKeywordsByStudent,
  searchKeywords,
  deleteSubscribedKeyword
} = require("../controllers/keywordController");
const validateAuth = require("../middleware/authMiddleware");
const { requireRole } = require("../middleware/authMiddleware");

router.post("/add", validateAuth, requireRole("college", "admin"), createKeyword);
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
router.get("/search/keywordByTerm", validateAuth, searchKeywords);
router.delete(
  "/:collegeId/subscribed/:keywordId",
  validateAuth,
  requireRole("college", "admin"),
  deleteSubscribedKeyword
);

module.exports = router;
