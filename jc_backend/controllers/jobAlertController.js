const JobAlert = require("../models/JobAlert");

exports.createJobAlert = async (req, res) => {
  try {
    const jobAlert = await JobAlert.create(req.body);
    res.status(201).json(jobAlert);
  } catch (err) {
    res.status(400).json({ message: "Error creating job alert", error: err.message });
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
