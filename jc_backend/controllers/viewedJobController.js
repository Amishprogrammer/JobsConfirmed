const JobClick = require("../models/JobClick");
const Student = require("../models/Student");
const College = require("../models/College");
const User = require("../models/User");
const Bookmark = require("../models/Bookmark");

exports.getViewedJobs = async (req, res) => {
  const { page = 1, limit = 10 } = req.query;

  const email = req.user.email;

  let userId = null;
  const user = await User.findOne({ email });
  userId = user ? user._id : null;

  if (!userId) {
    return res.status(404).json({
      message: `User with email ${email} not found or role mismatch.`,
    });
  }

  try {
    const pageNum = parseInt(page, 10) || 1;
    const limitNum = parseInt(limit, 10) || 10;
    const skip = (pageNum - 1) * limitNum;

    let history = await JobClick.find({
      user: userId,
    })
      .populate("job")
      .populate("jobAlert")
      .sort({ clickedAt: -1 })
      .skip(skip)
      .limit(limitNum)
      .exec();

    const alertIds = history.map((a) => a.jobAlert._id);

    let bookmarks = await Bookmark.find({
        jobAlert: { $in: alertIds },
        user: userId,
      }).select("jobAlert");

    const bookmarkedAlertIds = bookmarks.map((b) => b.jobAlert.toString());
    // Add `isBookmarked` field to each viewed job
    history = history.map((viewedJob) => ({
      ...viewedJob.toObject(),
      isBookmarked: bookmarkedAlertIds.includes(
        viewedJob.jobAlert._id.toString()
      ),
    }));

    const total = await JobClick.countDocuments({
      userId: userId,
    });

    res.status(200).json({
      page: pageNum,
      totalRecords: total,
      viewedJobs: history,
      totalPages: Math.ceil(total / limitNum),
    });
  } catch (error) {
    console.error("Error fetching job history:", error);
    res
      .status(500)
      .json({ message: "Internal Server Error", error: error.message });
  }
};
