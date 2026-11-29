// Read-only diagnostic: lists every user with role, college, and whether a
// Student record exists for them — no writes, safe to run any time.
// Run: node scripts/list-users.js

require("dotenv").config();
const mongoose = require("mongoose");
const User = require("../models/User");
const Student = require("../models/Student");

const MONGO_URI = process.env.MONGO_URI || process.env.MONGODB_URI;

async function main() {
  if (!MONGO_URI) {
    console.error("MONGO_URI (or MONGODB_URI) is not set.");
    process.exit(1);
  }
  await mongoose.connect(MONGO_URI, { serverSelectionTimeoutMS: 8000 });

  const users = await User.find({}).select("email role college permissions");
  for (const u of users) {
    let studentNote = "";
    if (u.role === "student") {
      const student = await Student.findOne({ user: u._id });
      studentNote = student ? " (has Student record)" : " (NO Student record — resolveStudentId will 404)";
    }
    console.log(`${u.email}  role=${u.role}  college=${u.college || "none"}  permissions=[${(u.permissions || []).join(", ")}]${studentNote}`);
  }

  await mongoose.disconnect();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
