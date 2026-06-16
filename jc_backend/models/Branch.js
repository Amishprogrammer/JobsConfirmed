const mongoose = require("mongoose");

const branchSchema = new mongoose.Schema(
  {
    college: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "College",
      required: true,
      index: true,
    },
    name: { type: String, required: true, trim: true, maxlength: 120 },
    code: { type: String, required: true, trim: true, uppercase: true, maxlength: 16 },
    description: { type: String, default: "", maxlength: 500 },
    isActive: { type: Boolean, default: true },
  },
  { timestamps: true }
);

branchSchema.index({ college: 1, code: 1 }, { unique: true });
branchSchema.index({ college: 1, name: 1 }, { unique: true });

module.exports = mongoose.model("Branch", branchSchema);
