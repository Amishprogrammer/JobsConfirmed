const express = require("express");
const router = express.Router();

const {
  getPublicKey
} = require("../controllers/keyController");
const validateAuth = require("../middleware/authMiddleware");

router.get("/get-public-key", validateAuth, getPublicKey);

module.exports = router;
