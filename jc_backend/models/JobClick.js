const mongoose = require("mongoose");

// Append-only click event log. Every job-link click is a NEW document, so
// time-windowed and time-bucketed engagement metrics are accurate. (Previously
// this was upserted on {jobAlert,user}, which froze _id/createdAt at the first
// click and made every windowed metric undercount — see metricController.)
const jobClickSchema = new mongoose.Schema(
  {
    job: { type: mongoose.Schema.Types.ObjectId, ref: "Job", required: true },
    jobAlert: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "JobAlert",
      required: true,
    },
    user: { type: mongoose.Schema.Types.ObjectId, ref: "User", required: true },
    clickedAt: { type: Date, default: Date.now },
  },
  { timestamps: true }
);

// Serves the windowed engagement aggregations ({ user: {$in}, clickedAt: {$gte} }).
jobClickSchema.index({ user: 1, clickedAt: -1 });
// Serves the "viewed jobs" distinct-by-alert history (group by jobAlert, latest first).
jobClickSchema.index({ user: 1, jobAlert: 1, clickedAt: -1 });

module.exports = mongoose.model("JobClick", jobClickSchema);
