const mongoose = require("mongoose");

const collegeHomeContentSchema = new mongoose.Schema(
  {
    college: { type: mongoose.Schema.Types.ObjectId, ref: "College", required: true },
    content: { type: String, required: true },
  },
  { timestamps: true }
);

module.exports = mongoose.model("CollegeHomeContent", collegeHomeContentSchema);
