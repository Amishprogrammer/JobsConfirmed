const express = require("express");
const {
  getUsers,
  toggleBlockUser,
  getUserAccountDetails,
  verifyAccount,
  registerUser,
  resendInvitationEmail,
  deleteUser,
  updateUser,
  changePassword,
} = require("../controllers/userController");
const validateAuth = require("../middleware/authMiddleware");
const { requireRole } = validateAuth;

const router = express.Router();

router.get(
  "/:college_id/users-with-role",
  validateAuth,
  requireRole("college", "admin"),
  getUsers
);
router.post(
  "/:college_id/:user_id/toggle-block",
  validateAuth,
  requireRole("college", "admin"),
  toggleBlockUser
);
router.get("/account-with-token/:token", getUserAccountDetails);
router.post("/account/verify", verifyAccount);
router.post("/account/change-password", validateAuth, changePassword);
router.post(
  "/:college_id/register",
  validateAuth,
  requireRole("college", "admin"),
  registerUser
);
router.post("/invite-resend/:user_id", validateAuth, resendInvitationEmail);
router.delete(
  "/:college_id/:user_id/delete",
  validateAuth,
  requireRole("college", "admin"),
  deleteUser
);
router.patch(
  "/:college_id/:user_id/update",
  validateAuth,
  requireRole("college", "admin"),
  updateUser
);

module.exports = router;
