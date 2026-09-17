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

module.exports = mongoose.model("Job", jobSchema);
