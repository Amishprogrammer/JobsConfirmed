const express = require("express");
const { createJob, getJobs, getJobById } = require("../controllers/jobController");
const validateAuth = require("../middleware/authMiddleware");
const { requireRole } = require("../middleware/authMiddleware");

const router = express.Router();

router.post("/", validateAuth, requireRole("admin"), createJob);
router.get("/", validateAuth, getJobs);
// Needed by the desktop client to resolve a single job by id (e.g. a
// draft/apply run targeting one specific job) -- same auth as the list
// route, no extra permission, since job postings aren't sensitive data.
router.get("/:id", validateAuth, getJobById);

module.exports = router;
