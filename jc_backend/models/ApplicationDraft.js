const mongoose = require("mongoose");

// Includes both the "official" lifecycle statuses (drafted through
// rejected) and the outcomes easy_apply_walker.py/external_ats_walker.py
// actually write today (skipped/failed/manual_required) — Python writes
// directly to this collection, bypassing Mongoose, so this enum must stay
// a superset of every status string those scripts use.
const STATUSES = [
  "drafted",
  "edited",
  "approved",
  "submitting",
  "submitted",
  "submit_failed",
  "rejected",
  "skipped",
  "failed",
  "manual_required",
];

const FIELD_TYPES = ["text", "textarea", "select", "radio", "checkbox", "numeric", "tel", "email"];

const applicationDraftSchema = new mongoose.Schema(
  {
    student: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Student",
      required: true,
      index: true,
    },
    job: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Job",
      required: true,
      index: true,
    },
    status: {
      type: String,
      enum: STATUSES,
      default: "drafted",
      index: true,
    },
    batch_id: { type: String, index: true },
    answers: [
      {
        question_text: { type: String, default: "" },
        field_type: { type: String, enum: FIELD_TYPES, default: "text" },
        // Full option list for select/radio/checkbox questions, so the
        // review UI can offer a real dropdown/choice control instead of a
        // plain text box — the applicant reviewing shouldn't have to guess
        // what LinkedIn's own valid choices were. Empty for free-text
        // questions.
        options: { type: [String], default: [] },
        drafted_answer: { type: String, default: "" },
        edited_answer: { type: String, default: null },
        confidence: { type: String, enum: ["high", "low", "skipped"], default: "high" },
        source: { type: String, enum: ["llm", "profile_field", "cached"], default: "llm" },
      },
    ],
    resume_version_used: { type: String, default: "" },
    draft_error: { type: String, default: "" },
    debug_run_id: { type: String, default: "" },
  },
  { timestamps: true }
);

applicationDraftSchema.index({ student: 1, job: 1 }, { unique: true });
applicationDraftSchema.index({ student: 1, status: 1, createdAt: -1 });

module.exports = mongoose.model("ApplicationDraft", applicationDraftSchema);
module.exports.STATUSES = STATUSES;
