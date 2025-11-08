const express = require("express");
const router = express.Router();
const validateAuth = require("../middleware/authMiddleware");

const { getPermissions } = require("../controllers/permissionController");

router.get("/get-permissions", validateAuth, getPermissions);

module.exports = router;
