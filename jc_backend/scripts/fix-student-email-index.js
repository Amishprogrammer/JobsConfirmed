// Diagnoses and (with --drop) fixes a stale unique index on
// students.email — a field that no longer exists in models/Student.js.
// Every Student document missing that field indexes as email: null, and a
// unique index only tolerates ONE null, so right now at most one Student
// document can exist at all; every other insert (a real signup, or this
// repo's own seed/test scripts) hits E11000 on that phantom field.
//
// Run first (read-only): node scripts/fix-student-email-index.js
// Then, once you've confirmed it's safe:
//   node scripts/fix-student-email-index.js --drop

require("dotenv").config();
const mongoose = require("mongoose");

const MONGO_URI = process.env.MONGO_URI || process.env.MONGODB_URI;

async function main() {
  if (!MONGO_URI) {
    console.error("MONGO_URI (or MONGODB_URI) is not set.");
    process.exit(1);
  }
  await mongoose.connect(MONGO_URI, { serverSelectionTimeoutMS: 8000 });

  const coll = mongoose.connection.collection("students");
  const indexes = await coll.indexes();
  console.log("Current indexes on students:");
  indexes.forEach((idx) => console.log(`  ${idx.name}: ${JSON.stringify(idx.key)}${idx.unique ? " (unique)" : ""}`));

  const staleIndex = indexes.find((idx) => idx.name === "email_1");
  if (!staleIndex) {
    console.log("\nNo email_1 index found — nothing to do.");
    await mongoose.disconnect();
    return;
  }

  const docsWithEmail = await coll.countDocuments({ email: { $exists: true } });
  console.log(`\nFound stale index 'email_1'. ${docsWithEmail} student document(s) actually have an 'email' field (should be 0, since Student.js no longer defines one).`);

  if (process.argv.includes("--drop")) {
    await coll.dropIndex("email_1");
    console.log("Dropped index 'email_1'.");
  } else {
    console.log("\nRe-run with --drop to remove it: node scripts/fix-student-email-index.js --drop");
  }

  await mongoose.disconnect();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
