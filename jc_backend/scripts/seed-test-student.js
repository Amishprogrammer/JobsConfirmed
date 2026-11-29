// Creates (idempotently) a dedicated, harmless test student account for
// smoke-testing /api/client/* — separate from any of your real
// college/admin accounts, so nothing real gets touched. Points at the
// is_platform_default College (see scripts/seed-default-college.js) and
// pre-grants manage_own_applications + auto_outreach so all four new
// endpoints (jobs/ingest, referral-candidates/ingest, outreach-event,
// application-result) can be exercised in one pass.
//
// Run: node scripts/seed-test-student.js

require("dotenv").config();
const mongoose = require("mongoose");
const bcrypt = require("bcryptjs");
const User = require("../models/User");
const Student = require("../models/Student");
const College = require("../models/College");
const ProfessionalLevel = require("../models/ProfessionalLevel");

const MONGO_URI = process.env.MONGO_URI || process.env.MONGODB_URI;
const TEST_EMAIL = "test.student.smoketest@jobsconfirmed.local";
const TEST_PASSWORD = "SmokeTest#12345"; // only meaningful if you log in via /api/auth/login instead of minting a token

async function main() {
  if (!MONGO_URI) {
    console.error("MONGO_URI (or MONGODB_URI) is not set.");
    process.exit(1);
  }
  await mongoose.connect(MONGO_URI, { serverSelectionTimeoutMS: 8000 });

  const platformCollege = await College.findOne({ is_platform_default: true });
  if (!platformCollege) {
    console.error("No is_platform_default College found — run `npm run seed:default-college` first.");
    process.exit(1);
  }

  let level = await ProfessionalLevel.findOne({ value: "entry" });
  if (!level) {
    level = await ProfessionalLevel.create({ label: "Entry Level", value: "entry" });
    console.log("Created ProfessionalLevel 'entry'.");
  }

  let user = await User.findOne({ email: TEST_EMAIL });
  if (!user) {
    const hashed = await bcrypt.hash(TEST_PASSWORD, 10);
    user = await User.create({
      name: "Smoke Test Student",
      email: TEST_EMAIL,
      password: hashed,
      role: "student",
      college: platformCollege._id,
      isVerified: true,
      permissions: ["manage_own_applications", "auto_outreach"],
    });
    console.log(`Created User ${TEST_EMAIL}.`);
  } else {
    const missing = ["manage_own_applications", "auto_outreach"].filter(
      (p) => !(user.permissions || []).includes(p)
    );
    if (missing.length) {
      user.permissions = [...(user.permissions || []), ...missing];
      await user.save();
      console.log(`Added missing permission(s) to existing user: ${missing.join(", ")}`);
    } else {
      console.log(`User ${TEST_EMAIL} already exists with both permissions.`);
    }
  }

  let student = await Student.findOne({ user: user._id });
  if (!student) {
    student = await Student.create({
      user: user._id,
      name: "Smoke Test Student",
      experience_level: level._id,
      college: platformCollege._id,
      linkedin_url: "https://linkedin.com/in/smoke-test-student",
      portfolio_url: "https://example.com/smoke-test-student",
      graduation_year: 2026,
    });
    console.log("Created Student record.");
  } else {
    console.log("Student record already exists.");
  }

  console.log(`\nDone. Test student email: ${TEST_EMAIL}`);
  console.log(`Next: node scripts/mint-client-token.js ${TEST_EMAIL}`);

  await mongoose.disconnect();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
