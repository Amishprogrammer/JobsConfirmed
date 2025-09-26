const StudentRange = require("../models/StudentRange");

exports.getStudentRanges = async (req, res) => {
  try {
    const ranges = await StudentRange.find().sort({ value: 1 });
    res.json(ranges);
  } catch (error) {
    res.status(500).json({ message: "Error fetching student ranges", error });
  }
};
