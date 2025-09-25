const mongoose = require("mongoose");

const studentSchema = new mongoose.Schema(
  {
    name: { type: String, required: true },
    email: { type: String, required: true, unique: true },
    password: { type: String, required: true },

    experience_level: {
      type: String,
      enum: ["Intern", "Entry level", "Mid level", "Senior level"],
      required: true,
    },

    college_name: { type: String, required: true },

    linkedin_url: { type: String },
    portfolio_url: { type: String },
    graduation_year: { type: Number },
  },
  { timestamps: true }
);

module.exports = mongoose.model("Student", studentSchema);
