const mongoose = require("mongoose");

const studentSchema = new mongoose.Schema(
  {
    name: { type: String, required: true },
    email: { type: String, required: true, unique: true },
    password: { type: String, required: true },

    experience_level: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "ProfessionalLevel",
      required: true,
    },

    // Reference College by ObjectId
    college: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "College",
      required: true,
    },

    linkedin_url: { type: String, required: true },
    portfolio_url: { type: String, required: true },
    graduation_year: { type: Number, required: true },
    resume_url: { type: String, default: "" },
    comments: { type: String, default: "" },
    isVerified: { type: Boolean, default: false },
    isBlocked: { type: Boolean, default: false },
    subscribed_keywords: [{ type: mongoose.Schema.Types.ObjectId, ref: "Keyword" }],
  },
  { timestamps: true }
);

module.exports = mongoose.model("Student", studentSchema);
