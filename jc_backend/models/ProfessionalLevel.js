const mongoose = require("mongoose");

const professionalLevelSchema = new mongoose.Schema(
  {
    label: { type: String, required: true },
    value: { type: String, required: true },
  },
  { timestamps: true, collection: "professional_level" }
);

module.exports = mongoose.model("ProfessionalLevel", professionalLevelSchema);
