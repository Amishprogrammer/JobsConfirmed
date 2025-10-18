const express = require("express");
const { createContactRequest } = require("../controllers/contactRequestController");

const router = express.Router();

router.post("/", createContactRequest);

module.exports = router;
