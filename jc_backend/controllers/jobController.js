const Job = require("../models/Job");

const MAX_PAGE_SIZE = 100;

exports.createJob = async (req, res) => {
  try {
    const job = await Job.create(req.body);
    res.status(201).json(job);
  } catch (err) {
    res.status(400).json({ message: "Error creating job", error: err.message });
  }
};

exports.getJobById = async (req, res) => {
  try {
    const job = await Job.findById(req.params.id).lean();
    if (!job) {
      return res.status(404).json({ message: "Job not found" });
    }
    res.json({ job });
  } catch (err) {
    res.status(400).json({ message: "Error fetching job", error: err.message });
  }
};

exports.getJobs = async (req, res) => {
  try {
    const page = Math.max(1, parseInt(req.query.page, 10) || 1);
    const limit = Math.min(
      MAX_PAGE_SIZE,
      Math.max(1, parseInt(req.query.limit, 10) || 25)
    );
    const skip = (page - 1) * limit;

    const filter = {};
    if (req.query.source) filter.source = req.query.source;
    if (req.query.company) filter.company = { $regex: req.query.company, $options: "i" };
    if (req.query.q) filter.job_title = { $regex: req.query.q, $options: "i" };

    const [jobs, total] = await Promise.all([
      Job.find(filter).sort({ _id: -1 }).skip(skip).limit(limit).lean(),
      Job.countDocuments(filter),
    ]);

    res.json({
      jobs,
      page,
      limit,
      total,
      totalPages: Math.ceil(total / limit),
    });
  } catch (err) {
    res.status(500).json({ message: "Error fetching jobs", error: err.message });
  }
};
