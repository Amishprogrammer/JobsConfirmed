const mongoose = require("mongoose");

const bookmarkSchema = new mongoose.Schema(
  {
    jobAlert: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "JobAlert",
      required: true,
    },
    user: { type: mongoose.Schema.Types.ObjectId, required: true },
    job: { type: mongoose.Schema.Types.ObjectId, ref: "Job", required: true },
    bookmarkedAt: { type: Date, default: Date.now },
  },
  { timestamps: true }
);

module.exports = mongoose.model("Bookmark", bookmarkSchema);
