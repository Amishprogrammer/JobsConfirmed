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

    // JobClick is an append-only event log (one row per click), so dedupe to one
    // entry per jobAlert here — keeping the most recent click — and paginate that
    // distinct set. Orphaned clicks (job/jobAlert deleted) are dropped via $unwind.
    // The page data and the total are computed by a single $facet over the SAME
    // joined pipeline so the count never disagrees with what is renderable.
    const pre = [
      { $match: { user: userId } },
      { $sort: { clickedAt: -1 } },
      { $group: { _id: "$jobAlert", job: { $first: "$job" }, clickedAt: { $first: "$clickedAt" } } },
      { $lookup: { from: "jobs", localField: "job", foreignField: "_id", as: "job" } },
      { $unwind: "$job" },
      { $lookup: { from: "jobalerts", localField: "_id", foreignField: "_id", as: "jobAlert" } },
      { $unwind: "$jobAlert" },
    ];

    const [result] = await JobClick.aggregate([
      ...pre,
      {
        $facet: {
          data: [{ $sort: { clickedAt: -1 } }, { $skip: skip }, { $limit: limitNum }],
          totalCount: [{ $count: "count" }],
        },
      },
    ]);

    const viewedJobs = result?.data || [];
    const total = result?.totalCount?.[0]?.count || 0;

    const alertIds = viewedJobs.map((a) => a._id);
    const bookmarks = await Bookmark.find({
      jobAlert: { $in: alertIds },
      user: userId,
    }).select("jobAlert");
    const bookmarkedAlertIds = new Set(bookmarks.map((b) => b.jobAlert.toString()));

    const history = viewedJobs.map((viewedJob) => ({
      ...viewedJob,
      isBookmarked: bookmarkedAlertIds.has(viewedJob._id.toString()),
    }));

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
