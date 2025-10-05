const ProfessionalLevel = require("../models/ProfessionalLevel");

exports.getProfessionalLevels = async (req, res) => {
  try {
    const levels = await ProfessionalLevel.find().sort({ value: 1 });
    res.json(levels);
  } catch (error) {
    res.status(500).json({ message: "Error fetching professional levels", error });
  }
};
