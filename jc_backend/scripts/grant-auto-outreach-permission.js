#!/usr/bin/env node
/* ---------------------------------------------------------------------------
 * grant-auto-outreach-permission.js
 *
 * One-off: create the "auto_outreach" Permission (if missing) and grant it
 * to a single User by email. This gates the desktop app's Connect/Follow/
 * Message automation — see the desktop-app plan's "Gating auto-messaging"
 * section: off by default for every student, granted individually by the
 * platform admin (this script), exactly like manage_own_applications
 * (grant-easy-apply-permission.js) already works. For a college-affiliated
 * student, delegating this to their college admin is a later, optional
 * addition — an individual account has no college admin at all, so this
 * script (run by the platform admin) is always the fallback path.
 *
 * Usage (from jc_backend/):
 *   node scripts/grant-auto-outreach-permission.js [email]
 *
 * Defaults to OWNER_EMAIL env var, then the fallback below.
 * Reads MONGO_URI from .env. Idempotent — safe to re-run.
 *
 * NOTE: the permission is baked into the JWT at login time, but the
 * desktop app's GET /api/client/runtime-config reads live from the DB
 * instead, so a running client picks this up on its next poll without
 * needing to log out and back in. The web frontend still relies on the
 * JWT, so log out/in there to see it reflected.
 * ---------------------------------------------------------------------------
 */

require("dotenv").config();
const mongoose = require("mongoose");

const TARGET_EMAIL = (
  process.argv[2] ||
  process.env.OWNER_EMAIL ||
  "amishsingh1210@gmail.com"
).toLowerCase();

const PERMISSION_KEY = "auto_outreach";

async function main() {
  if (!process.env.MONGO_URI) {
    console.error("MONGO_URI not set. Aborting.");
    process.exit(1);
  }

  await mongoose.connect(process.env.MONGO_URI, { autoIndex: true });
  const Permission = require("../models/Permission");
  const User = require("../models/User");

  let permission = await Permission.findOne({ key: PERMISSION_KEY });
  if (!permission) {
    permission = await Permission.create({
      key: PERMISSION_KEY,
      name: "Automated Outreach",
      type: "addon",
      role: "student",
      description:
        "Run the desktop app's Connect/Follow/Message automation on the student's own LinkedIn account. Off by default — grant only to selective, informed users.",
    });
    console.log(`✓ Created permission: ${permission.key}`);
  } else {
    console.log(`• Permission already exists: ${permission.key}`);
  }

  const user = await User.findOne({ email: TARGET_EMAIL });
  if (!user) {
    console.error(`No user found with email ${TARGET_EMAIL}. Aborting.`);
    process.exit(1);
  }

  if (!user.permissions.includes(PERMISSION_KEY)) {
    user.permissions.push(PERMISSION_KEY);
    await user.save();
    console.log(`✓ Granted ${PERMISSION_KEY} to ${user.email}`);
  } else {
    console.log(`• ${user.email} already has ${PERMISSION_KEY}`);
  }

  console.log("\nThe desktop app picks this up on its next runtime-config poll.");
  await mongoose.disconnect();
}

main().catch((err) => {
  console.error("Grant failed:", err);
  process.exit(1);
});
