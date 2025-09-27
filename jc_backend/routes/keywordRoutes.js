const express = require("express");
const router = express.Router();

const { createKeyword, getKeywordsByCollege } = require("../controllers/keywordController");
const validateAuth = require("../middleware/authMiddleware");

router.post("/add", validateAuth, createKeyword);
router.get("/:collegeId", validateAuth, getKeywordsByCollege);

module.exports = router;
