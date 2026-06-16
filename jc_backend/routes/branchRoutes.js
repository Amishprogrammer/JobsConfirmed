const express = require("express");
const router = express.Router();
const validateAuth = require("../middleware/authMiddleware");
const { requireRole } = require("../middleware/authMiddleware");
const {
  createBranch,
  listBranches,
  updateBranch,
  deleteBranch,
} = require("../controllers/branchController");

router.get("/:college_id", validateAuth, listBranches);
router.post("/:college_id", validateAuth, requireRole("college", "admin"), createBranch);
router.patch("/:branch_id", validateAuth, requireRole("college", "admin"), updateBranch);
router.delete("/:branch_id", validateAuth, requireRole("college", "admin"), deleteBranch);

module.exports = router;
