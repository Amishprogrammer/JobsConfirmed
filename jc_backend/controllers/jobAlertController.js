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
    const jobAlerts = await JobAlert.find()
      .populate("keyword")
      .populate("job");
    res.json(jobAlerts);
  } catch (err) {
    res.status(500).json({ message: "Error fetching job alerts", error: err.message });
  }
};
