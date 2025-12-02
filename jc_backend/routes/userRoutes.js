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

const router = express.Router();

router.get("/:college_id/users-with-role", validateAuth, getUsers);
router.post(
  "/:college_id/:user_id/toggle-block",
  validateAuth,
  toggleBlockUser
);
router.get("/account-with-token/:token", getUserAccountDetails);
router.post("/account/verify", verifyAccount);
router.post("/account/change-password", validateAuth, changePassword);
router.post("/:college_id/register", validateAuth, registerUser);
router.post("/invite-resend/:user_id", validateAuth, resendInvitationEmail);
router.delete("/:college_id/:user_id/delete", validateAuth, deleteUser);
router.patch("/:college_id/:user_id/update", validateAuth, updateUser);

module.exports = router;
