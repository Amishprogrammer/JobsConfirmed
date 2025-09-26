const express = require("express");
const {
  getCountries,
  getStates,
  getCities,
} = require("../controllers/locationController");

const router = express.Router();

router.get("/countries", getCountries);
router.get("/states/:countryId", getStates);
router.get("/cities/:stateId", getCities);

module.exports = router;
