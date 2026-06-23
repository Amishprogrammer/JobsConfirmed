const express = require("express");
const { addRelation, getRelations } =  require("../controllers/relationController.js");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

router.post("/", validateAuth, addRelation);    // Subscribe keyword to college
router.get("/", validateAuth, getRelations);    // List relations

module.exports = router;
