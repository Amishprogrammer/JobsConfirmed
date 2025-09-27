const express = require("express");
const { addRelation, getRelations } =  require("../controllers/relationController.js");

const router = express.Router();

router.post("/", addRelation);    // Subscribe keyword to college
router.get("/", getRelations);    // List relations

module.exports = router;
