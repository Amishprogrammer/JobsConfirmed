const express = require("express");
const router = express.Router();
const {
  searchCompanies,
  getReferralsByCompany,
} = require("../controllers/companyController");
const validateAuth = require("../middleware/authMiddleware");

router.get("/search", validateAuth, searchCompanies);
router.get("/:companyId/referrals", validateAuth, getReferralsByCompany);

module.exports = router;