const Keyword = require("../models/Keyword");
const KeywordCollegeRelation = require("../models/KeywordCollegeRelation");

exports.createKeyword = async (req, res) => {
  try {
    let { keyword, collegeId } = req.body;
    keyword = keyword.trim().toLowerCase();
    if (!keyword || !collegeId) {
      return res.status(400).json({ message: "Keyword and collegeId are required" });
    }

    // Find if keyword already exists
    let existingKeyword = await Keyword.findOne({ keyword: keyword });

    // If keyword doesn't exist, create it
    if (!existingKeyword) {
      existingKeyword = new Keyword({ keyword });
      await existingKeyword.save();
    }

    // Check if relation already exists
    const existingRelation = await KeywordCollegeRelation.findOne({
      keyword: existingKeyword._id,
      college: collegeId,
    });

    if (existingRelation) {
      return res.status(400).json({ message: "This keyword is already added for the college" });
    }

    // Create relation
    const relation = new KeywordCollegeRelation({
      keyword: existingKeyword._id,
      college: collegeId,
    });
    await relation.save();

    res.status(201).json({
      message: "Keyword and relation saved successfully",
      keyword: existingKeyword,
      relation,
    });
  } catch (err) {
    console.error(err);
    res.status(500).json({ message: err.message });
  }
};

exports.getKeywordsByCollege = async (req, res) => {
  try {
    const { collegeId } = req.params;
    console.log("Fetching keywords for collegeId:", collegeId);
    if (!collegeId) {
      return res.status(400).json({ message: "collegeId is required" });
    }
    // populate keyword details in a single query
    const relations = await KeywordCollegeRelation.find({ college: collegeId })
      .populate("keyword")
      .lean();

    const keywords = relations.map(rel => ({
      _id: rel.keyword._id,
      keyword: rel.keyword.keyword,
      createdAt: rel.keyword.createdAt,
      updatedAt: rel.keyword.updatedAt,
    }));

    res.json({ keywords });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};