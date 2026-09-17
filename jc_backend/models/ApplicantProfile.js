const mongoose = require("mongoose");

const WORK_AUTH_OPTIONS = [
  "citizen",
  "permanent_resident",
  "visa_required",
  "not_applicable",
];

const applicantProfileSchema = new mongoose.Schema(
  {
    student: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Student",
      required: true,
      unique: true,
      index: true,
    },
    work_authorization: {
      type: String,
      enum: WORK_AUTH_OPTIONS,
      default: "not_applicable",
    },
    notice_period_days: { type: Number, default: 0 },
    expected_ctc_lpa: { type: Number, default: null },
    years_experience: { type: Number, default: 0 },
    willing_to_relocate: { type: Boolean, default: false },
    current_location: { type: String, default: "" },
    phone: { type: String, default: "" },
    qa_pairs: [
      {
        question_pattern: { type: String, trim: true, lowercase: true },
        answer: { type: String, default: "" },
        updatedAt: { type: Date, default: Date.now },
      },
    ],
    resumes: [
      {
        label: { type: String, required: true, trim: true },
        keywords: { type: [String], default: [] },
        resume_url: { type: String, required: true },
        is_primary: { type: Boolean, default: false },
        resume_text: { type: String, default: "" },
        resume_text_extracted_at: { type: Date, default: null },
      },
    ],
  },
  { timestamps: true }
);

module.exports = mongoose.model("ApplicantProfile", applicantProfileSchema);
module.exports.WORK_AUTH_OPTIONS = WORK_AUTH_OPTIONS;
