const express = require("express");
const { createKeyword, getKeywords } = require("../controllers/keywordController");
const router = express.Router();

router.post("/", createKeyword);
router.get("/", getKeywords);

module.exports = router;
