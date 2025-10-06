const express = require("express");
const router = express.Router();
const { getProfessionalLevels } = require("../controllers/professionalLevelController");

router.get("/", getProfessionalLevels);

module.exports = router;
