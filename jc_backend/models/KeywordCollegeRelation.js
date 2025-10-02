const mongoose = require("mongoose");

const keywordCollegeRelationSchema = new mongoose.Schema(
  {
    keyword: { type: mongoose.Schema.Types.ObjectId, ref: "Keyword", required: true },
    college: { type: mongoose.Schema.Types.ObjectId, ref: "College", required: true },
  },
  { timestamps: true }
);

keywordCollegeRelationSchema.index({ keyword: 1, college: 1 }, { unique: true });

module.exports = mongoose.model("KeywordCollegeRelation", keywordCollegeRelationSchema);
