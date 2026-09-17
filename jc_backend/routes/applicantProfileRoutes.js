const express = require("express");
const { getMyProfile, upsertMyProfile } = require("../controllers/applicantProfileController");
const validateAuth = require("../middleware/authMiddleware");
const { requirePermission } = require("../middleware/authMiddleware");

const router = express.Router();

router.get("/me", validateAuth, requirePermission("manage_own_applications"), getMyProfile);
router.put("/me", validateAuth, requirePermission("manage_own_applications"), upsertMyProfile);

module.exports = router;
