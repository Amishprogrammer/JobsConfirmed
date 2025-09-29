const mongoose = require("mongoose");

const jobClickSchema = new mongoose.Schema(
  {
    jobId: { type: mongoose.Schema.Types.ObjectId, ref: "Job", required: true },
    jobAlertId: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "JobAlert",
      required: true,
    },
    collegeId: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "College",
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
    clickedAt: { type: Date, default: Date.now },
  },
  { timestamps: true }
);

module.exports = mongoose.model("JobClick", jobClickSchema);
