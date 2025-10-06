const { mongoose } = require("mongoose");
const JobAlert = require("../models/JobAlert");
const { redisClient } = require("../config/redis");

async function getAlerts(keyword, source = "", duration = 1) {
  const sinceDate = new Date(Date.now() - duration * 60 * 60 * 1000);
  const query = { keyword };

  query._id = {
    $gt: mongoose.Types.ObjectId.createFromTime(
      Math.floor(sinceDate.getTime() / 1000)
    ),
  };

  if (source) {
    let alerts = await JobAlert.find({ query });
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
      todays: `alerts:todays:${keyword}:24h`,
    };

    const results = await Promise.all([
      redisClient.get(redisKeys.linkedin),
      redisClient.get(redisKeys.instahyre),
      redisClient.get(redisKeys.todays),
    ]);

    if (results.every((v) => v !== null)) {
      return res.json({
        linkedinAlerts: parseInt(results[0]),
        instahyreAlerts: parseInt(results[1]),
        todaysAlerts: parseInt(results[2]),
      });
    }

    const metricsFromDB = {
      linkedinAlerts: await getAlerts(keyword, (source = "LinkedIn")),
      instahyreAlerts: await getAlerts(keyword, (source = "Instahyre")),
      todaysAlerts: await getAlerts(keyword, (source = ""), (duration = 24)),
    };

    await Promise.all([
      redisClient.setEx(redisKeys.linkedin, 1800, String(metricsFromDB.linkedinAlerts)),
      redisClient.setEx(
        redisKeys.instahyre,
        1800,
        String(metricsFromDB.instahyreAlerts)
      ),
      redisClient.setEx(redisKeys.todays, 1800, String(metricsFromDB.todaysAlerts)),
    ]);

    res.json(metricsFromDB);
  } catch (error) {
    console.error("Error fetching alert metrics:", error);
    res.status(500).json({ message: "Internal server error" });
  }
};
