const Keyword = require("../models/Keyword");

exports.createKeyword = async (req, res) => {
  try {
    const { keyword } = req.body;
    const existing = await Keyword.findOne({ keyword });
    if (existing) return res.status(400).json({ message: "Keyword already exists" });

    const newKeyword = new Keyword({ keyword });
    await newKeyword.save();
    res.status(201).json(newKeyword);
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

exports.getKeywords = async (req, res) => {
  try {
    const keywords = await Keyword.find();
    res.json(keywords);
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};
