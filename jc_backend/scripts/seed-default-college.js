#!/usr/bin/env node
/* ---------------------------------------------------------------------------
 * seed-default-college.js
 *
 * Create (or reuse) the one synthetic "platform" College — is_platform_default:
 * true — and point the platform superadmin's own User record at it.
 *
 * Why this exists: User.college and Student.college are both required, so
 * an admin account (and, later, an individual/no-college signup) still
 * needs *some* College to satisfy the schema. Rather than making that field
 * optional everywhere, this gives the superadmin (and eventually individual
 * accounts) one real, clearly-marked College to point at instead — see the
 * desktop-app plan's "Gating auto-messaging" section on individual accounts
 * having no college admin above them.
 *
 * Usage (from jc_backend/):
 *   node scripts/seed-default-college.js [email]
 *
 * Defaults to OWNER_EMAIL env var, then the same fallback the grant-*
 * scripts use. That user must already exist with role "admin" — this
 * script only re-points an existing superadmin's college, it doesn't
 * create the admin account itself (seed-admin.js is for the local-dev
 * college-admin demo account, a different thing).
 *
 * Reads MONGO_URI from .env. Idempotent — safe to re-run.
 * ---------------------------------------------------------------------------
 */

require("dotenv").config();
const mongoose = require("mongoose");

const TARGET_EMAIL = (
  process.argv[2] ||
  process.env.OWNER_EMAIL ||
  "amishsingh1210@gmail.com"
).toLowerCase();

const COLLEGE_NAME = process.env.PLATFORM_COLLEGE_NAME || "JobsConfirmed Platform";
const COLLEGE_WEBSITE = process.env.PLATFORM_COLLEGE_WEBSITE || "https://jobsconfirmed.com";

async function main() {
  if (!process.env.MONGO_URI) {
    console.error("MONGO_URI not set. Aborting.");
    process.exit(1);
  }

  await mongoose.connect(process.env.MONGO_URI, { autoIndex: true, serverSelectionTimeoutMS: 8000 });
  const Country = require("../models/Country");
  const State = require("../models/State");
  const City = require("../models/City");
  const College = require("../models/College");
  const User = require("../models/User");

  // Same lookup-or-create geography chain seed-admin.js uses — the address
  // fields are required by the College schema but meaningless for a
  // synthetic tenant, so they're clearly labeled rather than left blank.
  let country = await Country.findOne({ name: /^india$/i });
  if (!country) country = await Country.create({ name: "India", short_name: "IN", country_code: ["+91"] });

  let state = await State.findOne({ name: /^karnataka$/i });
  if (!state) state = await State.create({ name: "Karnataka", country: country._id });

  let city = await City.findOne({ name: /^bengaluru$/i });
  if (!city) city = await City.create({ name: "Bengaluru", state: state._id });

  let college = await College.findOne({ is_platform_default: true });
  if (!college) {
    college = await College.create({
      name: COLLEGE_NAME,
      college_website: COLLEGE_WEBSITE,
      country: country._id,
      state: state._id,
      city: city._id,
      address_line1: "N/A — platform account, not a real college",
      address_line2: "N/A",
      zip_code: "000000",
      contact: "N/A",
      poc_name: "N/A",
      poc_number: "N/A",
      student_limit: 0,
      keyword_limit: 0,
      is_platform_default: true,
    });
    console.log(`✓ Created platform college: ${college.name} (${college._id})`);
  } else {
    console.log(`• Reusing platform college: ${college.name} (${college._id})`);
  }

  const admin = await User.findOne({ email: TARGET_EMAIL });
  if (!admin) {
    console.error(`No user found with email ${TARGET_EMAIL}. Create the admin account first, then re-run.`);
    process.exit(1);
  }
  if (admin.role !== "admin") {
    console.error(`${admin.email} has role "${admin.role}", not "admin". Refusing to repoint a non-superadmin's college.`);
    process.exit(1);
  }

  if (String(admin.college) !== String(college._id)) {
    admin.college = college._id;
    await admin.save();
    console.log(`✓ Pointed ${admin.email}'s college at the platform college`);
  } else {
    console.log(`• ${admin.email} already points at the platform college`);
  }

  await mongoose.disconnect();
}

main().catch((err) => {
  console.error("Seed failed:", err);
  process.exit(1);
});
