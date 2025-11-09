const mongoose = require("mongoose");
const User = require("../models/User");

exports.getUsers = async (req, res) => {
  try {
    const { college_id } = req.params;
    const { role } = req.query;
    const query = { college: new mongoose.Types.ObjectId(college_id) };
    if (role) {
      query.role = role;
    }
    const users = await User.find(query).select("-password");
    res.status(200).json({ users });
  } catch (error) {
    console.error("Error fetching admin users:", error);
    res.status(500).json({ message: "Server error" });
  }
};

exports.toggleBlockUser = async (req, res) => {
  try {
    const { user_id, college_id } = req.params;
    const user = await User.findOne({
      _id: new mongoose.Types.ObjectId(user_id),
      college: new mongoose.Types.ObjectId(college_id),
    });
    if (!user) {
      return res.status(404).json({ message: "User not found" });
    }
    user.isBlocked = !user.isBlocked;
    await user.save();
    res
      .status(200)
      .json({
        message: `User has been ${user.isBlocked ? "blocked" : "unblocked"}`,
      });
  } catch (error) {
    console.error("Error toggling block status:", error);
    res.status(500).json({ message: "Server error" });
  }
};
