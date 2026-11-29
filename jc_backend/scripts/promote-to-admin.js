#!/usr/bin/env node
/* ---------------------------------------------------------------------------
 * promote-to-admin.js
 *
 * One-off: promote an existing User to role "admin" (the true platform
 * superadmin role — distinct from role "college", which seed-admin.js's
 * demo account uses) and point their college at the synthetic platform
 * College from seed-default-college.js.
 *
 * Requires the email to be passed explicitly (no silent hardcoded
 * fallback) — a role elevation is consequential enough that this script
 * should never guess which account to promote.
 *
 * Usage (from jc_backend/):
 *   node scripts/promote-to-admin.js you@example.com
 *
 * Run `npm run seed:default-college` first if it hasn't been run yet.
 * Reads MONGO_URI from .env. Idempotent — safe to re-run.
 * ---------------------------------------------------------------------------
 */

require("dotenv").config();
const mongoose = require("mongoose");

const TARGET_EMAIL = (process.argv[2] || "").toLowerCase();

async function main() {
  if (!TARGET_EMAIL) {
    console.error("Usage: node scripts/promote-to-admin.js <email>");
    process.exit(1);
  }
  if (!process.env.MONGO_URI) {
    console.error("MONGO_URI not set. Aborting.");
    process.exit(1);
  }

  await mongoose.connect(process.env.MONGO_URI, { autoIndex: true, serverSelectionTimeoutMS: 8000 });
  const College = require("../models/College");
  const User = require("../models/User");

  const college = await College.findOne({ is_platform_default: true });
  if (!college) {
    console.error('No platform college found — run "npm run seed:default-college" first.');
    process.exit(1);
  }

  const user = await User.findOne({ email: TARGET_EMAIL });
  if (!user) {
    console.error(`No user found with email ${TARGET_EMAIL}.`);
    process.exit(1);
  }

  const previousRole = user.role;
  const previousCollege = String(user.college);
  user.role = "admin";
  user.college = college._id;
  await user.save();

  console.log(`✓ Promoted ${user.email} from role "${previousRole}" to "admin"`);
  if (previousCollege !== String(college._id)) {
    console.log(`✓ Repointed ${user.email}'s college to the platform college (${college._id})`);
  } else {
    console.log(`• ${user.email} already pointed at the platform college`);
  }
  console.log("\nLog out and back in on the frontend to refresh your JWT with the new role.");

  await mongoose.disconnect();
}

main().catch((err) => {
  console.error("Promote failed:", err);
  process.exit(1);
});
