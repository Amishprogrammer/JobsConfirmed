// One-off cleanup: removes duplicate (job_link, source) Job documents
// before models/Job.js's new unique compound index is built (Mongoose
// builds indexes on connect, and a unique index build fails outright if
// duplicates already exist). Safe to run more than once — it's a no-op
// once there are no duplicate groups left.
//
// Run from jc_backend/:
//   node scripts/dedupe-jobs.js
// or:
//   npm run dedupe:jobs

require("dotenv").config();
const mongoose = require("mongoose");
const Job = require("../models/Job");

const MONGO_URI = process.env.MONGO_URI || process.env.MONGODB_URI;

async function main() {
  if (!MONGO_URI) {
    console.error("MONGO_URI (or MONGODB_URI) is not set in the environment.");
    process.exit(1);
  }

  await mongoose.connect(MONGO_URI, { serverSelectionTimeoutMS: 8000 });

  const dupeGroups = await Job.aggregate([
    {
      $group: {
        _id: { job_link: "$job_link", source: "$source" },
        ids: { $push: "$_id" },
        count: { $sum: 1 },
      },
    },
    { $match: { count: { $gt: 1 } } },
  ]);

  if (dupeGroups.length === 0) {
    console.log("No duplicate (job_link, source) pairs found. Safe to restart the backend and let the unique index build.");
    await mongoose.disconnect();
    return;
  }

  console.log(`Found ${dupeGroups.length} duplicate (job_link, source) group(s).`);

  let removed = 0;
  for (const group of dupeGroups) {
    // ObjectId hex strings sort chronologically — keep the oldest
    // (first-scraped) document, remove the rest, matching the
    // first-write-wins convention the Python scrapers already use
    // (check_duplicate()/safe_insert() in jc_scripts/core/db.py).
    const sortedIds = [...group.ids].sort((a, b) => a.toString().localeCompare(b.toString()));
    const [, ...toRemove] = sortedIds;
    if (toRemove.length) {
      const res = await Job.deleteMany({ _id: { $in: toRemove } });
      removed += res.deletedCount;
    }
  }

  console.log(`Removed ${removed} duplicate job document(s).`);
  console.log("Re-run this script to confirm 0 groups remain, then restart the backend so Mongoose can build the unique index.");
  await mongoose.disconnect();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
