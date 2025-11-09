const { mongoose } = require("mongoose");
const JobAlert = require("../models/JobAlert");
const { redisClient } = require("../config/redisClient");
const LoginHistory = require("../models/LoginHistory");
const JobClick = require("../models/JobClick");
const College = require("../models/College");
const User = require("../models/User");

async function getAlerts(keyword, source = "", duration = 1) {
  const sinceDate = new Date(Date.now() - duration * 60 * 60 * 1000);
  const query = { keyword };

  query._id = {
    $gt: mongoose.Types.ObjectId.createFromTime(
      Math.floor(sinceDate.getTime() / 1000)
    ),
  };
  if (source) {
    let alerts = await JobAlert.find(query).populate("job");
    alerts = alerts.filter((a) => a.job.source === source);
    return alerts.length;
  }

  let count = await JobAlert.countDocuments(query);
  return count;
}

exports.getAlertMetrics = async (req, res) => {
  try {
    const { keyword } = req.params;
    const redisKeys = {
      linkedin: `alerts:linkedin:${keyword}:1h`,
      instahyre: `alerts:instahyre:${keyword}:1h`,
      indeed: `alerts:indeed:${keyword}:1h`,
      todays: `alerts:todays:${keyword}:24h`,
    };

    const results = await Promise.all([
      redisClient.get(redisKeys.linkedin),
      redisClient.get(redisKeys.instahyre),
      redisClient.get(redisKeys.indeed),
      redisClient.get(redisKeys.todays),
    ]);

    if (results.every((v) => v !== null)) {
      return res.json({
        linkedinAlerts: parseInt(results[0]),
        instahyreAlerts: parseInt(results[1]),
        indeedAlerts: parseInt(results[2]),
        todaysAlerts: parseInt(results[3]),
      });
    }

    const metricsFromDB = {
      linkedinAlerts: await getAlerts(keyword, (source = "LinkedIn")),
      instahyreAlerts: await getAlerts(keyword, (source = "Instahyre")),
      indeedAlerts: await getAlerts(keyword, (source = "Indeed")),
      todaysAlerts: await getAlerts(keyword, (source = ""), (duration = 24)),
    };

    await Promise.all([
      redisClient.setEx(
        redisKeys.linkedin,
        300,
        String(metricsFromDB.linkedinAlerts)
      ),
      redisClient.setEx(
        redisKeys.instahyre,
        300,
        String(metricsFromDB.instahyreAlerts)
      ),
      redisClient.setEx(
        redisKeys.indeed,
        300,
        String(metricsFromDB.indeedAlerts)
      ),
      redisClient.setEx(
        redisKeys.todays,
        300,
        String(metricsFromDB.todaysAlerts)
      ),
    ]);

    res.json(metricsFromDB);
  } catch (error) {
    console.error("Error fetching alert metrics:", error);
    res.status(500).json({ message: "Internal server error" });
  }
};

exports.getDailyLoginMetrics = async (req, res) => {
  try {
    const role = req.user.role;
    if (role !== "college") {
      return res
        .status(403)
        .json({ message: "Only colleges can access login metrics" });
    }

    const { collegeId } = req.params;
    let { duration } = req.query;
    duration = parseInt(duration);

    const college = await College.findOne({ _id: collegeId });
    if (!college) {
      return res.status(404).json({ message: "College not found" });
    }
    const xDaysAgo = new Date(Date.now() - duration * 24 * 60 * 60 * 1000);
    const objectIdFromDate = new mongoose.Types.ObjectId(
      Math.floor(xDaysAgo.getTime() / 1000).toString(16) +
        "0000000000000000"
    );

    const dailyLogins = await LoginHistory.aggregate([
      {
        $match: {
          _id: { $gt: objectIdFromDate },
          role: "student",
          college: college._id,
        },
      },
      {
        $group: {
          _id: { $dateToString: { format: "%Y-%m-%d", date: "$createdAt" } },
          Logins: { $sum: 1 },
        },
      },
      { $sort: { _id: 1 } },
      {
        $project: {
          date: "$_id",
          Logins: 1,
          _id: 0,
        },
      },
    ]);

    // ---- Fill Missing Dates ----
    const filledLogins = [];
    const endDate = new Date();
    const dateMap = new Map(dailyLogins.map((d) => [d.date, d.Logins]));

    for (
      let d = new Date(xDaysAgo);
      d <= endDate;
      d.setDate(d.getDate() + 1)
    ) {
      const dateStr = d.toISOString().split("T")[0];
      filledLogins.push({
        date: dateStr,
        Logins: dateMap.get(dateStr) || 0,
      });
    }

    res.json(filledLogins);
  } catch (error) {
    console.error("Error fetching daily login metrics:", error);
    res.status(500).json({ message: "Internal server error" });
  }
};

exports.getKeywordJobClicks = async (req, res) => {
  try {
    const role = req.user.role;
    if (role !== "college") {
      return res
        .status(403)
        .json({ message: "Only colleges can access job click metrics" });
    }
    const { collegeId } = req.params;
    const college = await College.findOne({ _id: collegeId });
    if (!college) {
      return res.status(404).json({ message: "College not found" });
    }

    // Get all users from this college with role 'student'
    const students = await User.find({ college: college._id, role: "student" });
    const studentIds = students.map((s) => s._id);
    // Aggregate job clicks by keyword
    const clicks = await JobClick.aggregate([
      // Join with JobAlert to get jobAlert info
      {
        $match: { user: { $in: studentIds } },
      },
      {
        $lookup: {
          from: "jobalerts",
          localField: "jobAlert",
          foreignField: "_id",
          as: "jobAlert",
        },
      },
      { $unwind: "$jobAlert" },

      // Join with Keyword collection to get keyword name
      {
        $lookup: {
          from: "keywords",
          localField: "jobAlert.keyword",
          foreignField: "_id",
          as: "keywordDoc",
        },
      },
      { $unwind: "$keywordDoc" },

      // Group by keyword name
      {
        $group: {
          _id: "$keywordDoc._id",
          keyword: { $first: "$keywordDoc.keyword" },
          count: { $sum: 1 },
        },
      },
      { $sort: { count: -1 } },
    ]);

    // Split top 5 and rest
    const top5 = clicks.slice(0, 5);
    const rest = clicks.slice(5);

    res.json({ top5, rest });
  } catch (err) {
    console.error("Error fetching keyword job clicks:", err);
    res.status(500).json({ error: "Internal Server Error" });
  }
};
