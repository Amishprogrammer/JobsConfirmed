const mongoose = require("mongoose");

const jobClickSchema = new mongoose.Schema(
  {
    job: { type: mongoose.Schema.Types.ObjectId, ref: "Job", required: true },
    jobAlert: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "JobAlert",
      required: true,
    },
    user: { type: mongoose.Schema.Types.ObjectId, required: true },
    clickedAt: { type: Date, default: Date.now },
  },
  { timestamps: true }
);

module.exports = mongoose.model("JobClick", jobClickSchema);
