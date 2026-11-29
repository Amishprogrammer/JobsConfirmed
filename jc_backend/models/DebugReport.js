const mongoose = require("mongoose");

// Metadata only — the actual HTML/screenshot/perf-log bundle is relayed as
// an email attachment (see service/emailService.js#sendDebugReportEmail)
// and never persisted here. This doc exists so a spike in reports for one
// walker_step becomes a visible signal (selector drift, a new LinkedIn A/B
// test, etc.) without holding onto the debug payloads themselves — see the
// desktop-app plan's "Failure debug capture" section for the full policy:
// nothing is kept on the student's device once the email relay succeeds,
// and nothing is kept here beyond what's useful for spotting a pattern.
const debugReportSchema = new mongoose.Schema(
  {
    student: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Student",
      required: true,
      index: true,
    },
    walker_step: { type: String, required: true, trim: true, index: true },
    job: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Job",
      default: null,
    },
    debug_run_id: { type: String, default: "" },
    error_message: { type: String, default: "" },
    attachment_count: { type: Number, default: 0 },
    emailed: { type: Boolean, default: false },
    email_error: { type: String, default: "" },
  },
  { timestamps: true }
);

debugReportSchema.index({ walker_step: 1, createdAt: -1 });

module.exports = mongoose.model("DebugReport", debugReportSchema);
