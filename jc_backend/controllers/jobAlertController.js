const { mongoose } = require("mongoose");
const JobAlert = require("../models/JobAlert");
const JobClick = require("../models/JobClick");
const Student = require("../models/Student");
const Bookmark = require("../models/Bookmark");
const College = require("../models/College");
const User = require("../models/User");

const DURATION_PRESET_HOURS = {
  "30min": 0.5,
  "1hr": 1,
  "6hr": 6,
  "12hr": 12,
  "24hr": 24,
};

// Resolve the requested time window for job-alert filtering into {gt, lt} Dates.
// Priority: explicit [from,to] range > arbitrary minutes lookback > legacy preset.
// Job alerts are time-ordered by _id, so callers convert these to ObjectId bounds.
function resolveAlertTimeWindow(q) {
  if (q.from || q.to) {
    const from = q.from ? new Date(q.from) : null;
    const to = q.to ? new Date(q.to) : null;
    return {
      gt: from && !Number.isNaN(from.getTime()) ? from : null,
      lt: to && !Number.isNaN(to.getTime()) ? to : null,
    };
  }
  const mins = parseInt(q.durationMinutes, 10);
  if (!Number.isNaN(mins) && mins > 0) {
    return { gt: new Date(Date.now() - mins * 60 * 1000), lt: null };
  }
  if (q.duration && DURATION_PRESET_HOURS[q.duration] != null) {
    return { gt: new Date(Date.now() - DURATION_PRESET_HOURS[q.duration] * 3600 * 1000), lt: null };
  }
  return { gt: null, lt: null };
}

function objectIdFromDate(date) {
  return mongoose.Types.ObjectId.createFromTime(Math.floor(date.getTime() / 1000));
}

exports.storeJobClick = async (req, res) => {
  try {
    const { job } = req.body;
    const { jobAlert } = req.params;

    const email = req.user.email;
    const user = await User.findOne({ email });

    // Append-only: every click is its own event so engagement metrics windowed
    // by clickedAt are accurate. De-duplication for the "viewed jobs" history is
    // done at read time (viewedJobController groups by jobAlert).
    const newClick = await JobClick.create({
      jobAlert,
      job,
      user: user._id,
      clickedAt: new Date(),
    });

    return res.status(201).json({ success: true, data: newClick });
  } catch (error) {
    console.error("Error storing job click:", error);
    res.status(500).json({ success: false, message: "Server error" });
  }
};

exports.bookmarkJobAlert = async (req, res) => {
  try {
    const { jobAlert } = req.params;
    const { job } = req.body;
    const email = req.user.email;

    const user = await User.findOne({ email });

    const query = {
      jobAlert,
      job,
      user: user._id,
      bookmarkedAt: new Date(),
    };
    const newBookmark = await Bookmark.insertOne(query);

    return res.status(201).json({ success: true, data: newBookmark });
  } catch (error) {
    console.error("Error storing job bookmark:", error);
    res.status(500).json({ success: false, message: "Server error" });
  }
};

exports.unBookmarkJobAlert = async (req, res) => {
  try {
    const { jobAlert } = req.params;

    const email = req.user.email;
    const user = await User.findOne({ email });

    const query = {
      jobAlert,
      user: user._id,
    };

    await Bookmark.deleteOne(query);

    return res.status(201).json({ success: true });
  } catch (error) {
    console.error("Error removing job bookmark:", error);
    res.status(500).json({ success: false, message: "Server error" });
  }
};

exports.getJobAlerts = async (req, res) => {
  try {
    const { keywordId } = req.params;
    const page = parseInt(req.query.page) || 1;
    const limit = parseInt(req.query.limit) || 10;
    const platform = req.query.platform || null;
    const experience = req.query.experience || null;

    const role = req.user.role;
    const email = req.user.email;
    const skip = (page - 1) * limit;

    const user = await User.findOne({ email, role });
    const userId = user ? user._id : null;

    if (!userId) {
      return res.status(404).json({
        message: `User with email ${email} not found or role mismatch.`,
      });
    }

    const match = { keyword: new mongoose.Types.ObjectId(keywordId) };
    if (experience) {
      match.experience = Number(experience);
    }

    const { gt, lt } = resolveAlertTimeWindow(req.query);
    if (gt || lt) {
      match._id = {};
      if (gt) match._id.$gt = objectIdFromDate(gt);
      if (lt) match._id.$lt = objectIdFromDate(lt);
    }

    // Build a pipeline that joins the referenced Job BEFORE paginating, so the
    // platform filter is applied in-DB and skip/limit operate on the filtered
    // set. (Previously platform was filtered in JS after .limit(), which dropped
    // jobs from each page and made `total` disagree with the rendered list.)
    const pre = [
      { $match: match },
      { $lookup: { from: "jobs", localField: "job", foreignField: "_id", as: "job" } },
      { $unwind: "$job" },
    ];
    if (platform) {
      pre.push({ $match: { "job.source": platform } });
    }

    const [result] = await JobAlert.aggregate([
      ...pre,
      { $sort: { _id: -1 } },
      {
        $facet: {
          data: [
            { $skip: skip },
            { $limit: limit },
            { $lookup: { from: "keywords", localField: "keyword", foreignField: "_id", as: "keyword" } },
            { $unwind: { path: "$keyword", preserveNullAndEmptyArrays: true } },
          ],
          totalCount: [{ $count: "count" }],
        },
      },
    ]);

    const alertsRaw = result?.data || [];
    const total = result?.totalCount?.[0]?.count || 0;
    const totalPages = Math.ceil(total / limit);

    const alertIds = alertsRaw.map((a) => a._id);
    const bookmarks = await Bookmark.find({
      user: userId,
      jobAlert: { $in: alertIds },
    }).select("jobAlert");
    const bookmarkedAlertIds = new Set(bookmarks.map((b) => b.jobAlert.toString()));

    const alerts = alertsRaw.map((alert) => ({
      ...alert,
      isBookmarked: bookmarkedAlertIds.has(alert._id.toString()),
    }));

    res.json({
      alerts,
      total,
      page,
      totalPages,
    });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};

// Exported for unit testing.
module.exports.resolveAlertTimeWindow = resolveAlertTimeWindow;
module.exports.objectIdFromDate = objectIdFromDate;
module.exports.DURATION_PRESET_HOURS = DURATION_PRESET_HOURS;
