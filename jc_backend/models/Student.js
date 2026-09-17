const mongoose = require("mongoose");

const PLACEMENT_STATUSES = [
  "seeking",
  "interviewing",
  "offered",
  "placed",
  "deferred",
  "not-seeking",
];

const studentSchema = new mongoose.Schema(
  {
    user: { type: mongoose.Schema.Types.ObjectId, ref: "User", required: true, index: true },
    name: { type: String, required: true, trim: true, maxlength: 100 },
    experience_level: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "ProfessionalLevel",
      required: true,
    },

    college: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "College",
      required: true,
      index: true,
    },

    branch: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Branch",
      default: null,
      index: true,
    },

    linkedin_url: { type: String, required: true, trim: true },
    portfolio_url: { type: String, required: true, trim: true },
    graduation_year: { type: Number, required: true, min: 2000, max: 2100 },
    resume_url: { type: String, default: "" },
    resume_text: { type: String, default: "" },
    resume_text_extracted_at: { type: Date, default: null },
    resume_text_source_url: { type: String, default: "" },
    comments: { type: String, default: "" },
    subscribed_keywords: [
      { type: mongoose.Schema.Types.ObjectId, ref: "Keyword" },
    ],

    placement_status: {
      type: String,
      enum: PLACEMENT_STATUSES,
      default: "seeking",
      index: true,
    },
    placement_company: { type: String, default: "" },
    placement_role: { type: String, default: "" },
    placement_package_lpa: { type: Number, default: null },
    placement_date: { type: Date, default: null },
  },
  { timestamps: true }
);

studentSchema.index({ college: 1, branch: 1 });
studentSchema.index({ college: 1, placement_status: 1 });

module.exports = mongoose.model("Student", studentSchema);
module.exports.PLACEMENT_STATUSES = PLACEMENT_STATUSES;

