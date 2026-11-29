const express = require("express");
const multer = require("multer");
const validateAuth = require("../middleware/authMiddleware");
const { requireRole } = require("../middleware/authMiddleware");
const {
  getRuntimeConfig,
  submitDebugReport,
  ingestJobs,
  ingestReferralCandidates,
  submitOutreachEvent,
  submitApplicationResult,
  createOrUpdateApplicationDraft,
} = require("../controllers/clientController");

const router = express.Router();

const MAX_DEBUG_ATTACHMENT_BYTES = parseInt(process.env.DEBUG_REPORT_MAX_BYTES || "15728640", 10); // 15MB
const ALLOWED_DEBUG_MIME_TYPES = new Set([
  "text/html",
  "text/plain",
  "application/json",
  "image/png",
  "image/jpeg",
]);

const debugUpload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: MAX_DEBUG_ATTACHMENT_BYTES, files: 5 },
  fileFilter: (req, file, cb) => {
    if (!ALLOWED_DEBUG_MIME_TYPES.has(file.mimetype)) {
      return cb(new Error(`Unsupported debug attachment type: ${file.mimetype}`));
    }
    return cb(null, true);
  },
});

// Everything here is student-scoped for now — see clientController.js's
// header comment. User/Student.college stays required (see
// scripts/seed-default-college.js): individual, no-real-college accounts
// point at the synthetic platform College instead of the field being
// made optional.
router.get("/runtime-config", validateAuth, requireRole("student"), getRuntimeConfig);
router.post("/debug-report", validateAuth, requireRole("student"), debugUpload.array("files", 5), submitDebugReport);

// Job aggregation / Referral discovery ingest — client scrapes locally,
// server dedups and stores centrally (see the plan's "What runs where").
router.post("/jobs/ingest", validateAuth, requireRole("student"), ingestJobs);
router.post("/referral-candidates/ingest", validateAuth, requireRole("student"), ingestReferralCandidates);

// Connect/Follow/Message outreach — auto_outreach-gated inside the
// controller itself (checks the live DB permission, not the JWT's).
router.post("/outreach-event", validateAuth, requireRole("student"), submitOutreachEvent);

// Final outcome of a client-run gemma4 auto-apply attempt.
router.post("/application-result", validateAuth, requireRole("student"), submitApplicationResult);

// Create/overwrite the client's own draft for a job (gemma4-drafted
// answers) — the client-side counterpart to easy_apply_walker.py's direct
// Mongo write, so a desktop-run draft shows up in the same review queue
// (GET /api/application-drafts) as a centrally-run one.
router.post("/application-draft", validateAuth, requireRole("student"), createOrUpdateApplicationDraft);

module.exports = router;
