#!/usr/bin/env node
/* ---------------------------------------------------------------------------
 * seed-admin.js
 *
 * Bootstrap a local-dev environment:
 *   1. Create (or reuse) a sample College.
 *   2. Create an admin/college user with a known password.
 *   3. Create a baseline set of academic branches (CSE, IT, EE, ME, ECE).
 *
 * Usage (from jc_backend/):
 *   ADMIN_EMAIL=admin@jobsconfirmed.local \
 *   ADMIN_PASSWORD='Admin@12345' \
 *   node scripts/seed-admin.js
 *
 * Defaults: admin@jobsconfirmed.local / Admin@12345
 *
 * Reads MONGO_URI from .env. Idempotent — safe to re-run.
 * ---------------------------------------------------------------------------
 */

require("dotenv").config();
const mongoose = require("mongoose");
const bcrypt = require("bcryptjs");

const ADMIN_EMAIL = (process.env.ADMIN_EMAIL || "admin@jobsconfirmed.local").toLowerCase();
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || "Admin@12345";
const ADMIN_NAME = process.env.ADMIN_NAME || "Demo Admin";
const COLLEGE_NAME = process.env.COLLEGE_NAME || "Demo Engineering College";
const COLLEGE_WEBSITE = process.env.COLLEGE_WEBSITE || "https://demo.jobsconfirmed.local";

const BRANCHES = [
  { code: "CSE", name: "Computer Science Engineering" },
  { code: "IT",  name: "Information Technology" },
  { code: "EE",  name: "Electrical Engineering" },
  { code: "ECE", name: "Electronics and Communication" },
  { code: "ME",  name: "Mechanical Engineering" },
];

async function main() {
  if (!process.env.MONGO_URI) {
    console.error("MONGO_URI not set. Aborting.");
    process.exit(1);
  }

  await mongoose.connect(process.env.MONGO_URI, { autoIndex: true });
  const Country = require("../models/Country");
  const State = require("../models/State");
  const City = require("../models/City");
  const College = require("../models/College");
  const User = require("../models/User");
  const Branch = require("../models/Branch");
  const Permission = require("../models/Permission");

  let country = await Country.findOne({ name: /^india$/i });
  if (!country) country = await Country.create({ name: "India", short_name: "IN", country_code: ["+91"] });

  let state = await State.findOne({ name: /^karnataka$/i });
  if (!state) state = await State.create({ name: "Karnataka", country: country._id });

  let city = await City.findOne({ name: /^bengaluru$/i });
  if (!city) city = await City.create({ name: "Bengaluru", state: state._id });

  let college = await College.findOne({ name: COLLEGE_NAME });
  if (!college) {
    college = await College.create({
      name: COLLEGE_NAME,
      college_website: COLLEGE_WEBSITE,
      country: country._id,
      state: state._id,
      city: city._id,
      address_line1: "123 Demo Lane",
      address_line2: "Whitefield",
      zip_code: "560066",
      contact: "9000000000",
      poc_name: "Placement Officer",
      poc_number: "9000000001",
      student_limit: 2000,
      keyword_limit: 25,
    });
    console.log(`✓ Created college: ${college.name}`);
  } else {
    console.log(`• Reusing college: ${college.name}`);
  }

  const basicPerms = await Permission.find({ role: { $in: ["college", "all"] } });
  const allKeys = basicPerms.map((p) => p.key);

  let admin = await User.findOne({ email: ADMIN_EMAIL });
  if (!admin) {
    const hashed = await bcrypt.hash(ADMIN_PASSWORD, 10);
    admin = await User.create({
      name: ADMIN_NAME,
      email: ADMIN_EMAIL,
      password: hashed,
      role: "college",
      college: college._id,
      permissions: allKeys,
      isVerified: true,
      isBlocked: false,
    });
    console.log(`✓ Created admin user: ${admin.email}`);
  } else {
    const hashed = await bcrypt.hash(ADMIN_PASSWORD, 10);
    admin.password = hashed;
    admin.isVerified = true;
    admin.isBlocked = false;
    admin.permissions = allKeys;
    await admin.save();
    console.log(`• Updated admin user: ${admin.email}`);
  }

  for (const b of BRANCHES) {
    const exists = await Branch.findOne({ college: college._id, code: b.code });
    if (!exists) {
      await Branch.create({
        college: college._id,
        code: b.code,
        name: b.name,
        description: "",
      });
      console.log(`  ✓ Branch: ${b.code} (${b.name})`);
    }
  }

  console.log("");
  console.log("─── Local-dev login ──────────────────────────────────");
  console.log(`  URL:      http://localhost:3000/login`);
  console.log(`  Email:    ${ADMIN_EMAIL}`);
  console.log(`  Password: ${ADMIN_PASSWORD}`);
  console.log("──────────────────────────────────────────────────────");

  await mongoose.disconnect();
}

main().catch((err) => {
  console.error("Seed failed:", err);
  process.exit(1);
});
