const express = require("express");
const router = express.Router();

const {
  createKeyword,
  getKeywordsByCollege,
  getSubscribedKeywordsByStudent,
} = require("../controllers/keywordController");
const validateAuth = require("../middleware/authMiddleware");

router.post("/add", validateAuth, createKeyword);
router.get("/:collegeId", validateAuth, getKeywordsByCollege);
router.get(
  "/:collegeId/subscribed",
  validateAuth,
  getSubscribedKeywordsByStudent
);

module.exports = router;
