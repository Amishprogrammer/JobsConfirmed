const Country = require("../models/Country");
const State = require("../models/State");
const City = require("../models/City");

// Get all countries
exports.getCountries = async (req, res) => {
  try {
    const countries = await Country.find().select("name");
    res.json(countries);
  } catch (err) {
    res.status(500).json({ error: "Failed to fetch countries" });
  }
};

// Get states by country
exports.getStates = async (req, res) => {
  try {
    const states = await State.find({ country: req.params.countryId }).select(
      "name"
    );
    res.json(states);
  } catch (err) {
    res.status(500).json({ error: "Failed to fetch states" });
  }
};

// Get cities by state
exports.getCities = async (req, res) => {
  try {
    const cities = await City.find({ state: req.params.stateId }).select(
      "name"
    );
    res.json(cities);
  } catch (err) {
    res.status(500).json({ error: "Failed to fetch cities" });
  }
};
