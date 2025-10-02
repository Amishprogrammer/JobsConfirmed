const express = require("express");
const { getViewedJobs } = require("../controllers/viewedJobController");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

router.get("/:email", validateAuth, getViewedJobs);

module.exports = router;
