const mongoose = require("mongoose");
const Branch = require("../models/Branch");
const Student = require("../models/Student");
const User = require("../models/User");

function ensureSameCollege(req, collegeId) {
  if (!req.user) return false;
  if (req.user.role === "admin") return true;
  const userCollege = req.user.dbUser?.college?.toString();
  return userCollege && userCollege === String(collegeId);
}

exports.createBranch = async (req, res) => {
  try {
    const { college_id } = req.params;
    if (!ensureSameCollege(req, college_id)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const { name, code, description } = req.body || {};
    if (!name || !code) {
      return res.status(400).json({ message: "Name and code are required" });
    }
    const branch = await Branch.create({
      college: new mongoose.Types.ObjectId(college_id),
      name: String(name).trim(),
      code: String(code).trim().toUpperCase(),
      description: description || "",
    });
    res.status(201).json({ branch });
  } catch (err) {
    if (err.code === 11000) {
      return res.status(409).json({ message: "Branch with that name or code already exists" });
    }
    res.status(500).json({ message: "Error creating branch", error: err.message });
  }
};

exports.listBranches = async (req, res) => {
  try {
    const { college_id } = req.params;
    if (!ensureSameCollege(req, college_id)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const branches = await Branch.find({
      college: new mongoose.Types.ObjectId(college_id),
    }).sort({ name: 1 });

    const studentCounts = await Student.aggregate([
      { $match: { college: new mongoose.Types.ObjectId(college_id), branch: { $ne: null } } },
      { $group: { _id: "$branch", count: { $sum: 1 } } },
    ]);
    const countMap = new Map(studentCounts.map((d) => [String(d._id), d.count]));

    res.json({
      branches: branches.map((b) => ({
        ...b.toObject(),
        student_count: countMap.get(String(b._id)) || 0,
      })),
    });
  } catch (err) {
    res.status(500).json({ message: "Error listing branches", error: err.message });
  }
};

exports.updateBranch = async (req, res) => {
  try {
    const { branch_id } = req.params;
    const branch = await Branch.findById(branch_id);
    if (!branch) return res.status(404).json({ message: "Branch not found" });
    if (!ensureSameCollege(req, branch.college)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const allowed = ["name", "code", "description", "isActive"];
    for (const key of allowed) {
      if (req.body[key] !== undefined) branch[key] = req.body[key];
    }
    if (branch.code) branch.code = String(branch.code).toUpperCase();
    await branch.save();
    res.json({ branch });
  } catch (err) {
    if (err.code === 11000) {
      return res.status(409).json({ message: "Branch name or code conflict" });
    }
    res.status(500).json({ message: "Error updating branch", error: err.message });
  }
};

exports.deleteBranch = async (req, res) => {
  try {
    const { branch_id } = req.params;
    const branch = await Branch.findById(branch_id);
    if (!branch) return res.status(404).json({ message: "Branch not found" });
    if (!ensureSameCollege(req, branch.college)) {
      return res.status(403).json({ message: "Forbidden" });
    }

    const linkedStudents = await Student.countDocuments({ branch: branch._id });
    if (linkedStudents > 0) {
      await Student.updateMany({ branch: branch._id }, { $set: { branch: null } });
    }
    await User.updateMany(
      { team_scope: branch._id },
      { $pull: { team_scope: branch._id } }
    );
    await branch.deleteOne();
    res.json({ message: "Branch deleted", unlinkedStudents: linkedStudents });
  } catch (err) {
    res.status(500).json({ message: "Error deleting branch", error: err.message });
  }
};
