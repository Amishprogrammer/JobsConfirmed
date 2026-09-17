const express = require("express");
const {
  listDrafts,
  getDraft,
  updateDraftAnswer,
  bulkApprove,
} = require("../controllers/applicationDraftController");
const validateAuth = require("../middleware/authMiddleware");
const { requirePermission } = require("../middleware/authMiddleware");

const router = express.Router();

const gate = requirePermission("manage_own_applications");

router.get("/", validateAuth, gate, listDrafts);
router.get("/:id", validateAuth, gate, getDraft);
router.patch("/:id", validateAuth, gate, updateDraftAnswer);
router.post("/bulk-approve", validateAuth, gate, bulkApprove);

module.exports = router;
