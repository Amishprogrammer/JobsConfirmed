const mongoose = require("mongoose");

// Append-only profile-click event log (every click is a new document) so the
// windowed engagement metrics in metricController count actual activity rather
// than a single frozen first-click row. See JobClick.js for the same rationale.
const profileClickSchema = new mongoose.Schema(
  {
    profile: { type: mongoose.Schema.Types.ObjectId, ref: "Profile", required: true },
    user: { type: mongoose.Schema.Types.ObjectId, ref: "User", required: true },
    clickedAt: { type: Date, default: Date.now },
  },
  { timestamps: true }
);

// Serves the windowed engagement aggregations ({ user: {$in}, clickedAt: {$gte} }).
profileClickSchema.index({ user: 1, clickedAt: -1 });

module.exports = mongoose.model("ProfileClick", profileClickSchema);
