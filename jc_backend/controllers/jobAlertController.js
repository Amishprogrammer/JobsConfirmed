const JobAlert = require("../models/JobAlert");
const JobClick = require("../models/JobClick");
const Student = require("../models/Student");

exports.storeJobClick = async (req, res) => {
  try {
    const { jobId, collegeId, role, email } = req.body;
    const { jobAlertId } = req.params;

    let studentId = null;
    if (role === "student"){
      const student = await Student.findOne({ email });
      studentId = student ? student._id : null;
    }

    const newClick = await JobClick.create({
      jobId,
      jobAlertId,
      collegeId,
      role,
      ...(role === "student" && studentId ? { studentId } : {})
    });

    return res.status(201).json({ success: true, data: newClick });
  } catch (error) {
    console.error("Error storing job click:", error);
    res.status(500).json({ success: false, message: "Server error" });
  }
};

exports.getJobAlerts = async (req, res) => {
  try {
    const { keywordId } = req.params;
    const page = parseInt(req.query.page) || 1;
    const limit = parseInt(req.query.limit) || 10;

    const skip = (page - 1) * limit;

    const alerts = await JobAlert.find({ keyword: keywordId })
      .populate("keyword")
      .populate("job")
      .sort({ _id: -1 })
      .skip(skip)
      .limit(limit);

    const total = await JobAlert.countDocuments({ keyword: keywordId });

    res.json({
      alerts,
      total,
      page,
      totalPages: Math.ceil(total / limit),
    });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};
