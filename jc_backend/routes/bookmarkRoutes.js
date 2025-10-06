const express = require("express");
const { getBookmarks } = require("../controllers/bookmarkController");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

router.get("/", validateAuth, getBookmarks);

module.exports = router;
