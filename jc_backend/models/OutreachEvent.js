const mongoose = require("mongoose");

// Log of client-side Connect/Follow/Message actions against a referral
// candidate (see models/Profile.js). Every submission is gated server-side
// by the auto_outreach permission (see
// scripts/grant-auto-outreach-permission.js) before it's accepted — see
// controllers/clientController.js#submitOutreachEvent. This is one row per
// attempt, not per profile: unlike the legacy referral_messaged/* flags
// still kept on Profile for backward compatibility with
// jc_scripts/core/linkedin/peoples/referral_messenger.py's own reporting,
// this append-only trail is what admin oversight of a deliberately
// small, hand-picked set of users (see the desktop-app plan's "Gating
// auto-messaging" section) actually needs — who did what, when, with
// what outcome, from which student's own account.
const ACTIONS = ["connect", "follow", "message"];
const STATUSES = ["sent", "failed", "skipped"];

const outreachEventSchema = new mongoose.Schema(
  {
    student: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Student",
      required: true,
      index: true,
    },
    profile: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Profile",
      required: true,
      index: true,
    },
    action: { type: String, enum: ACTIONS, required: true },
    status: { type: String, enum: STATUSES, required: true },
    message_text: { type: String, default: "" },
    error_message: { type: String, default: "" },
    debug_run_id: { type: String, default: "" },
    // Optional client-supplied idempotency key so a retried submission
    // (e.g. after a flaky connection on the student's machine) doesn't
    // double-log the same attempt. Sparse-ish via partialFilterExpression
    // so events that omit it don't collide with each other.
    client_event_id: { type: String, default: null },
  },
  { timestamps: true }
);

outreachEventSchema.index(
  { student: 1, client_event_id: 1 },
  { unique: true, partialFilterExpression: { client_event_id: { $type: "string" } } }
);
outreachEventSchema.index({ profile: 1, action: 1, createdAt: -1 });

module.exports = mongoose.model("OutreachEvent", outreachEventSchema);
module.exports.ACTIONS = ACTIONS;
module.exports.STATUSES = STATUSES;
