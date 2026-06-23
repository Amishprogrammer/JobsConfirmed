"use strict";

const mongoose = require("mongoose");
const Keyword = require("../models/Keyword");
const KeywordCollegeRelation = require("../models/KeywordCollegeRelation");
const Student = require("../models/Student");
const User = require("../models/User");
const College = require("../models/College");
const { ensureSameCollege } = require("../middleware/ownership");

const getKeywordLimitForCollege = async (collegeId) => {
  const college = await College.findById(collegeId);
  return college ? college.keyword_limit : null;
}

exports.createKeyword = async (req, res) => {
  try {
    let { keyword, collegeId } = req.body;
    
    keyword = keyword.trim().toLowerCase();
    if (!keyword || !collegeId) {
      return res
      .status(400)
      .json({ message: "Keyword and collegeId are required" });
    }

    if (!ensureSameCollege(req, collegeId)) {
      return res.status(403).json({ message: "Forbidden" });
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
      return res
      .status(400)
      .json({ message: "This keyword is already added for the college" });
    }
    
    const keywordLimit = await getKeywordLimitForCollege(collegeId);
    const existingRelationsCount = await KeywordCollegeRelation.countDocuments({ college: collegeId });

    if (keywordLimit !== null && existingRelationsCount >= keywordLimit) {
      return res.status(400).json({ message: `Keyword limit of ${keywordLimit} reached, cannot add more keywords.` });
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
    if (!collegeId) {
      return res.status(400).json({ message: "collegeId is required" });
    }
    if (!ensureSameCollege(req, collegeId)) {
      return res.status(403).json({ message: "Forbidden" });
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

exports.getSubscribedKeywordsByStudent = async (req, res) => {
  try {
    const { collegeId } = req.params;
    if (!collegeId) {
      return res.status(400).json({ message: "collegeId is required" });
    }
    if (!ensureSameCollege(req, collegeId)) {
      return res.status(403).json({ message: "Forbidden" });
    }

    const role = req.user.role;
    const email = req.user.email;

    let subscribed_keywords = [];
    if (role === "student") {
      const user = await User.findOne({ email });
      if (!user) {
        return res.status(404).json({ message: "User not found" });
      }
      const student = await Student.findOne({ user: user._id });
      if (!student) {
        return res.status(404).json({ message: "Student not found" });
      }
      subscribed_keywords = student.subscribed_keywords || [];
      if (subscribed_keywords.length === 0) {
        return res.json({ keywords: [] });
      }
    }

    // populate keyword details in a single query
    const relations = await KeywordCollegeRelation.find({
      college: collegeId,
      ...(role === "student" ? { keyword: { $in: subscribed_keywords } } : {}),
    })
      .populate("keyword")
      .lean();

    const keywords = relations.map((rel) => ({
      _id: rel.keyword._id,
      keyword: rel.keyword.keyword,
      createdAt: rel.keyword.createdAt,
      updatedAt: rel.keyword.updatedAt,
    }));

    if (role === "student") {
      return res.json({ keywords });
    }
    const keywordLimit = await getKeywordLimitForCollege(collegeId);
    const totalSubscribed = keywords.length;

    res.json({ keywords, totalSubscribed, keywordLimit });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

exports.getUnsubscribedKeywordsByStudent = async (req, res) => {
  try {
    const { collegeId } = req.params;
    if (!collegeId) {
      return res.status(400).json({ message: "collegeId is required" });
    }
    if (!ensureSameCollege(req, collegeId)) {
      return res.status(403).json({ message: "Forbidden" });
    }

    const role = req.user.role;
    const email = req.user.email;

    let subscribed_keywords = [];
    if (role === "student") {
      const user = await User.findOne({ email });
      if (!user) {
        return res.status(404).json({ message: "User not found" });
      }
      const student = await Student.findOne({ user: user._id });
      if (!student) {
        return res.status(404).json({ message: "Student not found" });
      }
      subscribed_keywords = student.subscribed_keywords || [];
    }

    // populate keyword details in a single query
    const relations = await KeywordCollegeRelation.find({
      college: collegeId,
      ...(role === "student" ? { keyword: { $nin: subscribed_keywords } } : {}),
    })
      .populate("keyword")
      .lean();

    const keywords = relations.map((rel) => ({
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

exports.searchKeywords = async (req, res) => {
  try {
    const { term } = req.query;
    if (!term) {
      return res.status(400).json({ message: "Search term is required" });
    }

    const keywords = await Keyword.find({
      keyword: { $regex: term, $options: "i" },
    });

    res.json({ keywords });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

exports.deleteSubscribedKeyword = async (req, res) => {
  try {
    const { collegeId, keywordId } = req.params;
    if (!collegeId || !keywordId) {
      return res
        .status(400)
        .json({ message: "collegeId and keywordId are required" });
    }
    if (!ensureSameCollege(req, collegeId)) {
      return res.status(403).json({ message: "Forbidden" });
    }

    const existingRelation = await KeywordCollegeRelation.findOne({
      keyword: new mongoose.Types.ObjectId(keywordId),
      college: new mongoose.Types.ObjectId(collegeId),
    });

    if (!existingRelation) {
      return res
        .status(404)
        .json({ message: "This Keyword is not subscribed by the college" });
    }

    await Student.updateMany(
      { college: new mongoose.Types.ObjectId(collegeId), subscribed_keywords: existingRelation.keyword },
      { $pull: { subscribed_keywords: existingRelation.keyword } }
    );

    await KeywordCollegeRelation.deleteOne({
      keyword: new mongoose.Types.ObjectId(keywordId),
      college: new mongoose.Types.ObjectId(collegeId),
    });

    res.json({ message: "Subscribed keyword deleted successfully" });

  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};
