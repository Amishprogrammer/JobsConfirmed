const express = require("express");
const { getAlertMetrics } = require("../controllers/metricController");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

router.get("/:keyword", validateAuth, getAlertMetrics);

module.exports = router;
