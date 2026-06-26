const KeywordCollegeRelation = require("../models/KeywordCollegeRelation.js");
const { ensureSameCollege } = require("../middleware/ownership.js");

exports.addRelation = async (req, res) => {
  try {
    const { keywordId, collegeId } = req.body;
    if (!ensureSameCollege(req, collegeId)) {
      return res.status(403).json({ message: "Forbidden" });
    }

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
    const query =
      req.user.role === "admin"
        ? {}
        : { college: req.user.dbUser.college };
    const relations = await KeywordCollegeRelation.find(query).populate("keyword").populate("college");
    res.json(relations);
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};
