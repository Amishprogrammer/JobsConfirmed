const express = require("express");
const { getUsers, toggleBlockUser } = require("../controllers/userController");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

router.get("/:college_id/users-with-role", validateAuth, getUsers);
router.post("/:college_id/:user_id/toggle-block", validateAuth, toggleBlockUser);

module.exports = router;