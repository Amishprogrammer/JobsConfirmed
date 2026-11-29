const mongoose = require("mongoose");

const jobSchema = new mongoose.Schema(
  {
    job_title: { type: String, required: true },
    source: { type: String, required: true },
    company: { type: String, required: true },
    location: { type: String, required: true },
    job_link: { type: String, required: true },
    time_posted: { type: Date, required: true },
    description: { type: String, default: "" },
    description_fetched_at: { type: Date, default: null },
    description_fetch_error: { type: String, default: "" }
  },
  { timestamps: true }
);

// Matches the dedup key the existing Python scrapers already use
// (safe_insert(jc_jobs_data, {"job_link": ..., "source": ...}, ...) in
// jc_scripts/core/indeed/jobs/job_scanner.py) — now enforced at the DB
// level because many client devices can ingest concurrently, not just
// one central scraper process. Run scripts/dedupe-jobs.js once before
// deploying this if any pre-existing (job_link, source) duplicates
// exist, or Mongoose's index build will fail.
jobSchema.index({ job_link: 1, source: 1 }, { unique: true });

module.exports = mongoose.model("Job", jobSchema);
