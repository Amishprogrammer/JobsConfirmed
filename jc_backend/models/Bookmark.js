const mongoose = require("mongoose");

const bookmarkSchema = new mongoose.Schema(
  {
    jobAlertId: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "JobAlert",
      required: true,
    },
    role: { type: String, enum: ["student", "college"], required: true },
    studentId: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Student",
      required: function () {
        return this.role === "student";
      },
    },
    collegeId: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "College",
      required: true,
    },
    jobId: { type: mongoose.Schema.Types.ObjectId, ref: "Job", required: true },
    bookmarkedAt: { type: Date, default: Date.now },
  },
  { timestamps: true }
);

module.exports = mongoose.model("Bookmark", bookmarkSchema);
