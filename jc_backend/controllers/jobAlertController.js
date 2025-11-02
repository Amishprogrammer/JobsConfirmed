const { mongoose } = require("mongoose");
const JobAlert = require("../models/JobAlert");
const JobClick = require("../models/JobClick");
const Student = require("../models/Student");
const Bookmark = require("../models/Bookmark");
const College = require("../models/College");
const User = require("../models/User");

exports.storeJobClick = async (req, res) => {
  try {
    const { job } = req.body;
    const { jobAlert } = req.params;

    const email = req.user.email;
    const user = await User.findOne({ email });

    const query = {
      jobAlert,
      user: user._id,
    };

    const update = {
      $set: {
        clickedAt: new Date(),
      },
      $setOnInsert: {
        job,
      },
    };

    const newClick = await JobClick.findOneAndUpdate(query, update, {
      new: true,
      upsert: true,
      setDefaultsOnInsert: true,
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
    const duration = req.query.duration || null;
    let total = parseInt(req.query.totalAlerts) || null;
    let totalPages = parseInt(req.query.totalPages) || null;

    const role = req.user.role;
    const email = req.user.email;
    let userId = null;
    const skip = (page - 1) * limit;

    const user = await User.findOne({ email, role });
    userId = user ? user._id : null;

    if (!userId) {
      return res.status(404).json({
        message: `User with email ${email} not found or role mismatch.`,
      });
    }

    const query = { keyword: keywordId };
    if (experience) {
      query.experience = Number(experience);
    }

    if (duration) {
      let hoursAgo;
      switch (duration) {
        case "30min":
          hoursAgo = 0.5;
          break;
        case "1hr":
          hoursAgo = 1;
          break;
        case "6hr":
          hoursAgo = 6;
          break;
        case "12hr":
          hoursAgo = 12;
          break;
        case "24hr":
          hoursAgo = 24;
          break;
        default:
          hoursAgo = null;
      }

      if (hoursAgo !== null) {
        const sinceDate = new Date(Date.now() - hoursAgo * 60 * 60 * 1000);
        query._id = {
          $gt: mongoose.Types.ObjectId.createFromTime(
            Math.floor(sinceDate.getTime() / 1000)
          ),
        };
      }
    }
    if (total === null && totalPages === null) {
      let totalQuery = await JobAlert.find(query).populate("job");
      total = totalQuery.length;
      if (platform) {
        total = totalQuery.filter((a) => a.job.source === platform).length;
      }
      totalPages = Math.ceil(total / limit);
    }


    let alerts = await JobAlert.find(query)
      .populate("keyword")
      .populate("job")
      .sort({ _id: -1 })
      .skip(skip)
      .limit(limit);

    if (platform) {
      alerts = alerts.filter((a) => a.job.source === platform);
    }

    const alertIds = alerts.map((a) => a._id);

    let bookmarks = [];
    bookmarks = await Bookmark.find({
        user: userId,
        jobAlert: { $in: alertIds },
      }).select("jobAlert");

    const bookmarkedAlertIds = bookmarks.map((b) => b.jobAlert.toString());

    // Add `isBookmarked` field to each alert
    alerts = alerts.map((alert) => ({
      ...alert.toObject(),
      isBookmarked: bookmarkedAlertIds.includes(alert._id.toString()),
    }));

    res.json({
      alerts,
      total,
      page,
      totalPages: totalPages,
    });
  } catch (err) {
    res.status(500).json({ message: err.message });
  }
};
