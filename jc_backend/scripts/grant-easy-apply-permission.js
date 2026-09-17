#!/usr/bin/env node
/* ---------------------------------------------------------------------------
 * grant-easy-apply-permission.js
 *
 * One-off: create the "manage_own_applications" Permission (if missing) and
 * grant it to a single User by email. This feature is personal-use-only for
 * now, so this is a manual script rather than a self-serve UI toggle.
 *
 * Usage (from jc_backend/):
 *   node scripts/grant-easy-apply-permission.js [email]
 *
 * Defaults to OWNER_EMAIL env var, then the fallback below.
 * Reads MONGO_URI from .env. Idempotent — safe to re-run.
 *
 * NOTE: the permission is baked into the JWT at login time — you must log
 * out and back in on the frontend for a freshly granted permission to show
 * up in your token.
 * ---------------------------------------------------------------------------
 */

require("dotenv").config();
const mongoose = require("mongoose");

const TARGET_EMAIL = (
  process.argv[2] ||
  process.env.OWNER_EMAIL ||
  "amishsingh121012@gmail.com"
).toLowerCase();

const PERMISSION_KEY = "manage_own_applications";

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
      name: "Manage Own Applications",
      type: "addon",
      role: "student",
      description:
        "Review and bulk-approve LLM-drafted Easy Apply answers before submission.",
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

  console.log("\nLog out and back in on the frontend to refresh your JWT.");
  await mongoose.disconnect();
}

main().catch((err) => {
  console.error("Grant failed:", err);
  process.exit(1);
});
