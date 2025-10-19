const express = require("express");
const { saveSubscription } = require("../controllers/pushSubscriptionController");

const router = express.Router();
const validateAuth = require("../middleware/authMiddleware");


router.post("/", validateAuth, saveSubscription);

module.exports = router;
