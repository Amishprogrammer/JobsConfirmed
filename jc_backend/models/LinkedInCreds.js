const mongoose = require("mongoose");

// DEPRECATED (2026-09-20): nothing in the app writes new documents here
// anymore -- studentController.js's saveLinkedInCredentials/
// getLinkedInCredentials both return 410 Gone without touching this
// collection. Nothing ever read these back out for actual automation
// either (no Python script queried `linkedincreds`), so this was a live
// credential-capture form with no consumer. Superseded by locally-captured
// LinkedIn sessions (see jc_scripts/core/linkedin/helpers/
// linkedin_session_setup.py). Model kept only so any pre-existing
// documents remain inspectable/exportable before a separate decision on
// deleting them.
const linkedInCredsSchema = new mongoose.Schema(
  {
    student: { type: mongoose.Schema.Types.ObjectId, ref: "Student", required: true, unique: true },
    username: { type: Object, required: true },
    password: { type: Object, required: true },
  },
  { timestamps: true }
);

module.exports = mongoose.model("LinkedInCreds", linkedInCredsSchema);