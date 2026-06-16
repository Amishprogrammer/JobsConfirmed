const express = require("express");
const { createJob, getJobs } = require("../controllers/jobController");
const validateAuth = require("../middleware/authMiddleware");
const { requireRole } = require("../middleware/authMiddleware");

const router = express.Router();

router.post("/", validateAuth, requireRole("admin"), createJob);
router.get("/", validateAuth, getJobs);

module.exports = router;
