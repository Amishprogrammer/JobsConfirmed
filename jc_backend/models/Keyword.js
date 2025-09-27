const mongoose = require("mongoose");

const keywordSchema = new mongoose.Schema(
  {
    keyword: { type: String, required: true, unique: true },
  },
  { timestamps: true }
);

module.exports = mongoose.model("Keyword", keywordSchema);
