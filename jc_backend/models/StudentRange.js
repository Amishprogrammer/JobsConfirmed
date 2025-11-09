const mongoose = require("mongoose");

const studentRangeSchema = new mongoose.Schema(
  {
    label: { type: String, required: true },
    value: { type: String, required: true },
    upperBound: { type: Number, required: true },
  },
  { timestamps: true, collection: "student_ranges" }
);

module.exports = mongoose.model("StudentRange", studentRangeSchema);
