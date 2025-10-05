const mongoose = require("mongoose");

const jobAlertSchema = new mongoose.Schema(
  {
    keyword: { type: mongoose.Schema.Types.ObjectId, ref: "Keyword", required: true },
    job: { type: mongoose.Schema.Types.ObjectId, ref: "Job", required: true },
    experience: { type: mongoose.Schema.Types.ObjectId, ref: "ProfessionalLevel", required: true },
    under10: { type: Boolean, default: false },
    latest: { type: Boolean, default: false },
    ease: { type: Boolean, default: false }
  },
  { timestamps: true }
);

module.exports = mongoose.model("JobAlert", jobAlertSchema);
