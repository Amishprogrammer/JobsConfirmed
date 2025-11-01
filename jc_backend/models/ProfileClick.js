const mongoose = require("mongoose");

const profileClickSchema = new mongoose.Schema(
  {
    profile: { type: mongoose.Schema.Types.ObjectId, ref: "Profile", required: true },
    user: { type: mongoose.Schema.Types.ObjectId, required: true },
    clickedAt: { type: Date, default: Date.now },
  },
  { timestamps: true }
);

module.exports = mongoose.model("ProfileClick", profileClickSchema);
