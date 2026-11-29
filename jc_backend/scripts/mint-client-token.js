// Local dev / smoke-testing utility ONLY: mints a valid client JWT for an
// existing user straight from JWT_SECRET, without needing that user's
// password. This exists because the automated assistant's own shell can't
// reach anything bound to this Mac's network stack (not Mongo, not this
// backend's port) — testing /api/client/* has to happen from a real
// terminal on this machine, and going through /api/auth/login from a raw
// curl means base64-encoding the password by hand and risks tripping the
// MAX_FAILED_ATTEMPTS lockout in controllers/authController.js on a typo.
// Minting the token here sidesteps all of that.
//
// Run:
//   node scripts/mint-client-token.js <email>
// With no email, lists student accounts to pick from.

require("dotenv").config();
const mongoose = require("mongoose");
const jwt = require("jsonwebtoken");
const User = require("../models/User");
const Student = require("../models/Student");

const MONGO_URI = process.env.MONGO_URI || process.env.MONGODB_URI;
const JWT_TTL_HOURS = 12; // matches controllers/authController.js's own constant

async function main() {
  if (!MONGO_URI) {
    console.error("MONGO_URI (or MONGODB_URI) is not set.");
    process.exit(1);
  }
  if (!process.env.JWT_SECRET) {
    console.error("JWT_SECRET is not set.");
    process.exit(1);
  }

  await mongoose.connect(MONGO_URI, { serverSelectionTimeoutMS: 8000 });

  const email = process.argv[2];
  if (!email) {
    const students = await User.find({ role: "student" }).select("email").limit(20);
    console.log("No email given. Student accounts:");
    students.forEach((u) => console.log(`  ${u.email}`));
    console.log("\nRe-run as: node scripts/mint-client-token.js <email>");
    await mongoose.disconnect();
    return;
  }

  const user = await User.findOne({ email: email.toLowerCase().trim() });
  if (!user) {
    console.error(`No user found with email ${email}`);
    process.exit(1);
  }
  if (user.role !== "student") {
    console.warn(
      `Warning: ${email} has role "${user.role}", not "student" — every /api/client/* route requires requireRole("student") and will 403 this token.`
    );
  }
  const student = await Student.findOne({ user: user._id });
  if (!student) {
    console.warn(
      `Warning: no Student record found for ${email} — clientController.js's resolveStudentId() will 404 on every /api/client/* call.`
    );
  }

  const token = jwt.sign(
    { id: user._id, role: user.role, email: user.email, permissions: user.permissions || [] },
    process.env.JWT_SECRET,
    { expiresIn: `${JWT_TTL_HOURS}h` }
  );

  console.log(`\nMinted a ${JWT_TTL_HOURS}h token for ${email} (role: ${user.role}).\n`);
  console.log(`export TOKEN="${token}"\n`);
  console.log("Smoke-test jobs/ingest:\n");
  console.log(
    `curl -s -X POST http://localhost:5000/api/client/jobs/ingest \\\n` +
      `  -H "Content-Type: application/json" \\\n` +
      `  -H "Authorization: Bearer $TOKEN" \\\n` +
      `  -d '{"jobs":[{"job_title":"Smoke Test Engineer","source":"SmokeTest","company":"JobsConfirmed","location":"Remote","job_link":"https://example.com/smoke-test-job-1","time_posted":"2026-09-20T00:00:00.000Z","description":"Smoke test"}]}'`
  );

  await mongoose.disconnect();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
