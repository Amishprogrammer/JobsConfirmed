const KeywordCollegeRelation = require("../models/KeywordCollegeRelation.js");

exports.addRelation = async (req, res) => {
  try {
    const { keywordId, collegeId } = req.body;
    const relation = await KeywordCollegeRelation.findOne({ keyword: keywordId, college: collegeId });
    if (relation) return res.status(400).json({ message: "Already subscribed" });

    const newRelation = new KeywordCollegeRelation({ keyword: keywordId, college: collegeId });
    await newRelation.save();
    res.status(201).json(newRelation);
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

exports.getRelations = async (req, res) => {
  try {
    const relations = await KeywordCollegeRelation.find().populate("keyword").populate("college");
    res.json(relations);
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};
