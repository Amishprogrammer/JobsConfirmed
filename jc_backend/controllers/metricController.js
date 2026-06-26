const { mongoose } = require("mongoose");
const JobAlert = require("../models/JobAlert");
const { redisClient } = require("../config/redisClient");
const LoginHistory = require("../models/LoginHistory");
const JobClick = require("../models/JobClick");
const ProfileClick = require("../models/ProfileClick");
const College = require("../models/College");
const Branch = require("../models/Branch");
const User = require("../models/User");
const Student = require("../models/Student");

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
    alerts = alerts.filter((a) => a.job && a.job.source === source);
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
      linkedinAlerts: await getAlerts(keyword, "LinkedIn"),
      instahyreAlerts: await getAlerts(keyword, "Instahyre"),
      indeedAlerts: await getAlerts(keyword, "Indeed"),
      todaysAlerts: await getAlerts(keyword, "", 24),
    };

    await Promise.all([
      redisClient.setEx(redisKeys.linkedin, 300, String(metricsFromDB.linkedinAlerts)),
      redisClient.setEx(redisKeys.instahyre, 300, String(metricsFromDB.instahyreAlerts)),
      redisClient.setEx(redisKeys.indeed, 300, String(metricsFromDB.indeedAlerts)),
      redisClient.setEx(redisKeys.todays, 300, String(metricsFromDB.todaysAlerts)),
    ]);

    res.json(metricsFromDB);
  } catch (error) {
    console.error("Error fetching alert metrics:", error);
    res.status(500).json({ message: "Internal server error" });
  }
};

function ensureCollegeAccess(req, collegeId) {
  if (!req.user) return false;
  if (req.user.role === "admin") return true;
  const userCollege = req.user.dbUser?.college?.toString();
  return userCollege && userCollege === String(collegeId);
}

function parseDurationDays(value, fallback = 30) {
  const parsed = parseInt(value, 10);
  if (Number.isNaN(parsed) || parsed <= 0) return fallback;
  return Math.min(365, parsed);
}

function objectIdAtTime(date) {
  return new mongoose.Types.ObjectId(
    Math.floor(date.getTime() / 1000).toString(16).padStart(8, "0") +
      "0000000000000000"
  );
}

exports.getDailyLoginMetrics = async (req, res) => {
  try {
    if (!["college", "admin"].includes(req.user.role)) {
      return res.status(403).json({ message: "Only colleges can access login metrics" });
    }

    const { collegeId } = req.params;
    if (!ensureCollegeAccess(req, collegeId)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const duration = parseDurationDays(req.query.duration, 30);

    const college = await College.findOne({ _id: collegeId });
    if (!college) return res.status(404).json({ message: "College not found" });

    const xDaysAgo = new Date(Date.now() - duration * 24 * 60 * 60 * 1000);

    const dailyLogins = await LoginHistory.aggregate([
      {
        $match: {
          _id: { $gt: objectIdAtTime(xDaysAgo) },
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
      { $project: { date: "$_id", Logins: 1, _id: 0 } },
    ]);

    const filledLogins = [];
    const endDate = new Date();
    const dateMap = new Map(dailyLogins.map((d) => [d.date, d.Logins]));
    for (let d = new Date(xDaysAgo); d <= endDate; d.setDate(d.getDate() + 1)) {
      const dateStr = d.toISOString().split("T")[0];
      filledLogins.push({ date: dateStr, Logins: dateMap.get(dateStr) || 0 });
    }

    res.json(filledLogins);
  } catch (error) {
    console.error("Error fetching daily login metrics:", error);
    res.status(500).json({ message: "Internal server error" });
  }
};

exports.getKeywordJobClicks = async (req, res) => {
  try {
    if (!["college", "admin"].includes(req.user.role)) {
      return res.status(403).json({ message: "Only colleges can access job click metrics" });
    }
    const { collegeId } = req.params;
    if (!ensureCollegeAccess(req, collegeId)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const college = await College.findOne({ _id: collegeId });
    if (!college) return res.status(404).json({ message: "College not found" });

    const branchId = req.query.branchId;
    const studentFilter = { college: college._id };
    if (branchId) studentFilter.branch = new mongoose.Types.ObjectId(branchId);

    let studentIds;
    if (branchId) {
      const branchStudents = await Student.find(studentFilter).select("user").lean();
      studentIds = branchStudents.map((s) => s.user);
    } else {
      const students = await User.find({ college: college._id, role: "student" }).select("_id").lean();
      studentIds = students.map((s) => s._id);
    }

    const clicks = await JobClick.aggregate([
      { $match: { user: { $in: studentIds } } },
      { $lookup: { from: "jobalerts", localField: "jobAlert", foreignField: "_id", as: "jobAlert" } },
      { $unwind: "$jobAlert" },
      { $lookup: { from: "keywords", localField: "jobAlert.keyword", foreignField: "_id", as: "keywordDoc" } },
      { $unwind: "$keywordDoc" },
      {
        $group: {
          _id: "$keywordDoc._id",
          keyword: { $first: "$keywordDoc.keyword" },
          count: { $sum: 1 },
        },
      },
      { $sort: { count: -1 } },
    ]);

    const top5 = clicks.slice(0, 5);
    const rest = clicks.slice(5);

    res.json({ top5, rest });
  } catch (err) {
    console.error("Error fetching keyword job clicks:", err);
    res.status(500).json({ error: "Internal Server Error" });
  }
};

// ───── Team / Branch dashboards ──────────────────────────────────────────

exports.getBranchOverview = async (req, res) => {
  try {
    const { collegeId } = req.params;
    if (!ensureCollegeAccess(req, collegeId)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const duration = parseDurationDays(req.query.duration, 30);
    const since = new Date(Date.now() - duration * 24 * 60 * 60 * 1000);
    const sinceOid = objectIdAtTime(since);
    const collegeOid = new mongoose.Types.ObjectId(collegeId);

    const [branches, allStudents] = await Promise.all([
      Branch.find({ college: collegeOid }).sort({ name: 1 }).lean(),
      Student.find({ college: collegeOid })
        .select("_id user branch placement_status")
        .lean(),
    ]);

    const studentByBranch = new Map();
    studentByBranch.set("__unassigned__", []);
    for (const b of branches) studentByBranch.set(String(b._id), []);
    for (const s of allStudents) {
      const key = s.branch ? String(s.branch) : "__unassigned__";
      if (!studentByBranch.has(key)) studentByBranch.set(key, []);
      studentByBranch.get(key).push(s);
    }

    const allUserIds = allStudents.map((s) => s.user);
    const [logins, jobClicks, profileClicks] = await Promise.all([
      LoginHistory.aggregate([
        { $match: { _id: { $gt: sinceOid }, user: { $in: allUserIds } } },
        { $group: { _id: "$user", count: { $sum: 1 } } },
      ]),
      JobClick.aggregate([
        { $match: { clickedAt: { $gte: since }, user: { $in: allUserIds } } },
        { $group: { _id: "$user", count: { $sum: 1 } } },
      ]),
      ProfileClick.aggregate([
        { $match: { clickedAt: { $gte: since }, user: { $in: allUserIds } } },
        { $group: { _id: "$user", count: { $sum: 1 } } },
      ]),
    ]);
    const loginMap = new Map(logins.map((d) => [String(d._id), d.count]));
    const jobClickMap = new Map(jobClicks.map((d) => [String(d._id), d.count]));
    const profileClickMap = new Map(profileClicks.map((d) => [String(d._id), d.count]));

    const buildRow = (label, students) => {
      let totalLogins = 0;
      let totalJobClicks = 0;
      let totalProfileClicks = 0;
      let activeStudents = 0;
      const placement = {
        seeking: 0,
        interviewing: 0,
        offered: 0,
        placed: 0,
        deferred: 0,
        "not-seeking": 0,
      };
      for (const s of students) {
        const u = String(s.user);
        const l = loginMap.get(u) || 0;
        const j = jobClickMap.get(u) || 0;
        const p = profileClickMap.get(u) || 0;
        totalLogins += l;
        totalJobClicks += j;
        totalProfileClicks += p;
        if (l + j + p > 0) activeStudents += 1;
        const status = s.placement_status || "seeking";
        if (placement[status] !== undefined) placement[status] += 1;
      }
      const studentCount = students.length;
      return {
        label,
        student_count: studentCount,
        active_student_count: activeStudents,
        engagement_rate: studentCount ? Math.round((activeStudents / studentCount) * 100) : 0,
        logins: totalLogins,
        job_clicks: totalJobClicks,
        profile_clicks: totalProfileClicks,
        placement,
        // "placed" means placed only; "offered" is reported separately so the
        // headline placement figures are not overstated.
        placed_count: placement.placed,
        offered_count: placement.offered,
        placement_rate: studentCount
          ? Math.round((placement.placed / studentCount) * 100)
          : 0,
      };
    };

    const branchRows = branches.map((b) => ({
      branch_id: String(b._id),
      code: b.code,
      ...buildRow(b.name, studentByBranch.get(String(b._id)) || []),
    }));
    const unassigned = studentByBranch.get("__unassigned__") || [];
    if (unassigned.length) {
      branchRows.push({ branch_id: null, code: "—", ...buildRow("Unassigned", unassigned) });
    }

    const totals = buildRow("All branches", allStudents);

    res.json({
      duration_days: duration,
      totals,
      branches: branchRows,
    });
  } catch (err) {
    console.error("Error building branch overview:", err);
    res.status(500).json({ message: "Internal server error", error: err.message });
  }
};

exports.getPlacementFunnel = async (req, res) => {
  try {
    const { collegeId } = req.params;
    if (!ensureCollegeAccess(req, collegeId)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const branchId = req.query.branchId;
    const collegeOid = new mongoose.Types.ObjectId(collegeId);
    const filter = { college: collegeOid };
    if (branchId) filter.branch = new mongoose.Types.ObjectId(branchId);

    const students = await Student.find(filter).select("user placement_status").lean();
    const stagesOrder = [
      { key: "registered", label: "Registered" },
      { key: "active", label: "Active (last 30d)" },
      { key: "engaged", label: "Engaged (job clicks)" },
      { key: "outreach", label: "Outreach (profile clicks)" },
      { key: "interviewing", label: "Interviewing" },
      { key: "offered", label: "Offered" },
      { key: "placed", label: "Placed" },
    ];

    const since = new Date(Date.now() - 30 * 24 * 60 * 60 * 1000);
    const sinceOid = objectIdAtTime(since);
    const userIds = students.map((s) => s.user);

    const [activeUsers, jobClickUsers, profileClickUsers] = await Promise.all([
      LoginHistory.distinct("user", { user: { $in: userIds }, _id: { $gt: sinceOid } }),
      JobClick.distinct("user", { user: { $in: userIds }, clickedAt: { $gte: since } }),
      ProfileClick.distinct("user", { user: { $in: userIds }, clickedAt: { $gte: since } }),
    ]);

    const activeSet = new Set(activeUsers.map(String));
    const jobClickSet = new Set(jobClickUsers.map(String));
    const profileClickSet = new Set(profileClickUsers.map(String));

    let interviewing = 0;
    let offered = 0;
    let placed = 0;
    for (const s of students) {
      if (s.placement_status === "interviewing") interviewing += 1;
      else if (s.placement_status === "offered") offered += 1;
      else if (s.placement_status === "placed") placed += 1;
    }

    const counts = {
      registered: students.length,
      active: activeSet.size,
      engaged: jobClickSet.size,
      outreach: profileClickSet.size,
      interviewing,
      offered,
      placed,
    };

    const stages = stagesOrder.map((s) => ({
      key: s.key,
      label: s.label,
      count: counts[s.key],
      conversion_pct: students.length ? Math.round((counts[s.key] / students.length) * 100) : 0,
    }));

    res.json({ stages, total: students.length });
  } catch (err) {
    console.error("Error building placement funnel:", err);
    res.status(500).json({ message: "Internal server error", error: err.message });
  }
};

exports.getBranchComparisonSeries = async (req, res) => {
  try {
    const { collegeId } = req.params;
    if (!ensureCollegeAccess(req, collegeId)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const duration = parseDurationDays(req.query.duration, 30);
    const metric = ["logins", "job_clicks", "profile_clicks"].includes(req.query.metric)
      ? req.query.metric
      : "logins";
    const since = new Date(Date.now() - duration * 24 * 60 * 60 * 1000);
    const collegeOid = new mongoose.Types.ObjectId(collegeId);

    const [branches, students] = await Promise.all([
      Branch.find({ college: collegeOid }).sort({ name: 1 }).lean(),
      Student.find({ college: collegeOid }).select("user branch").lean(),
    ]);

    const userToBranch = new Map();
    for (const s of students) userToBranch.set(String(s.user), s.branch ? String(s.branch) : null);

    const collectionMap = {
      logins: LoginHistory,
      job_clicks: JobClick,
      profile_clicks: ProfileClick,
    };
    const Coll = collectionMap[metric];
    // Clicks carry their event time in clickedAt; logins in createdAt. Window and
    // bucket on the correct field so re-clicks land on the day they happened.
    const timeField = metric === "logins" ? "createdAt" : "clickedAt";

    const raw = await Coll.aggregate([
      { $match: { [timeField]: { $gte: since }, user: { $in: students.map((s) => s.user) } } },
      {
        $group: {
          _id: {
            date: { $dateToString: { format: "%Y-%m-%d", date: `$${timeField}` } },
            user: "$user",
          },
          c: { $sum: 1 },
        },
      },
    ]);

    const branchSeries = {};
    for (const b of branches) branchSeries[String(b._id)] = {};
    branchSeries.__unassigned__ = {};

    for (const r of raw) {
      const branch = userToBranch.get(String(r._id.user)) || "__unassigned__";
      const date = r._id.date;
      if (!branchSeries[branch]) branchSeries[branch] = {};
      branchSeries[branch][date] = (branchSeries[branch][date] || 0) + r.c;
    }

    const dates = [];
    const endDate = new Date();
    for (let d = new Date(since); d <= endDate; d.setDate(d.getDate() + 1)) {
      dates.push(d.toISOString().split("T")[0]);
    }

    const series = branches.map((b) => ({
      branch_id: String(b._id),
      name: b.name,
      code: b.code,
      values: dates.map((d) => branchSeries[String(b._id)][d] || 0),
    }));
    if (Object.keys(branchSeries.__unassigned__).length) {
      series.push({
        branch_id: null,
        name: "Unassigned",
        code: "—",
        values: dates.map((d) => branchSeries.__unassigned__[d] || 0),
      });
    }

    res.json({ metric, duration_days: duration, dates, series });
  } catch (err) {
    console.error("Error building branch comparison:", err);
    res.status(500).json({ message: "Internal server error", error: err.message });
  }
};

exports.getCollegeSummary = async (req, res) => {
  try {
    const { collegeId } = req.params;
    if (!ensureCollegeAccess(req, collegeId)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const collegeOid = new mongoose.Types.ObjectId(collegeId);
    const since30 = new Date(Date.now() - 30 * 24 * 60 * 60 * 1000);
    const since30Oid = objectIdAtTime(since30);
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const todayOid = objectIdAtTime(today);

    const [totalStudents, verifiedStudents, students, branches] = await Promise.all([
      User.countDocuments({ college: collegeOid, role: "student" }),
      User.countDocuments({ college: collegeOid, role: "student", isVerified: true }),
      Student.find({ college: collegeOid }).select("user placement_status").lean(),
      Branch.countDocuments({ college: collegeOid }),
    ]);

    const placement = { seeking: 0, interviewing: 0, offered: 0, placed: 0, deferred: 0, "not-seeking": 0 };
    for (const s of students) {
      const k = s.placement_status || "seeking";
      if (placement[k] !== undefined) placement[k] += 1;
    }

    const userIds = students.map((s) => s.user);
    const [loginsToday, logins30, jobClicks30, profileClicks30] = await Promise.all([
      LoginHistory.countDocuments({ college: collegeOid, _id: { $gt: todayOid } }),
      LoginHistory.countDocuments({ college: collegeOid, _id: { $gt: since30Oid } }),
      JobClick.countDocuments({ user: { $in: userIds }, clickedAt: { $gte: since30 } }),
      ProfileClick.countDocuments({ user: { $in: userIds }, clickedAt: { $gte: since30 } }),
    ]);

    res.json({
      students: {
        total: totalStudents,
        verified: verifiedStudents,
        pending_verification: totalStudents - verifiedStudents,
      },
      branches_count: branches,
      engagement_30d: {
        logins: logins30,
        job_clicks: jobClicks30,
        profile_clicks: profileClicks30,
      },
      logins_today: loginsToday,
      placement,
      // placed only — "offered" is available in the placement breakdown above.
      placement_rate: students.length
        ? Math.round((placement.placed / students.length) * 100)
        : 0,
    });
  } catch (err) {
    console.error("Error building college summary:", err);
    res.status(500).json({ message: "Internal server error", error: err.message });
  }
};
