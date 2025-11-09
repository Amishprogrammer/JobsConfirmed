const express = require("express");
const dotenv = require("dotenv");
const cors = require("cors");
const cookieParser = require("cookie-parser");
const connectDB = require("./config/dbClient");
const { connectRedis } = require("./config/redisClient");
const path = require("path");

dotenv.config();
connectDB();

const app = express();
app.use(
  cors({
    origin: [process.env.FRONTEND_URI, process.env.FRONTEND_URI_LOCALHOST],
    credentials: true,
  })
);
app.use(express.json());
app.use(express.urlencoded({ extended: true }));
app.use(cookieParser());

(async () => {
  await connectRedis();
})();

app.use("/health", (req, res) => {
  res.status(200).send("Services are up and running!");
});

const authRoutes = require("./routes/authRoutes");
app.use("/api/auth", authRoutes);

const collegeRoutes = require("./routes/collegeRoutes");
app.use("/api/colleges", collegeRoutes);

const studentRoutes = require("./routes/studentRoutes");
app.use("/api/students", studentRoutes);

const locationRoutes = require("./routes/locationRoutes");
app.use("/api/locations", locationRoutes);

const studentRangeRoutes = require("./routes/studentRangeRoutes");
app.use("/api/student-ranges", studentRangeRoutes);

const professionalLevelRoutes = require("./routes/professionalLevelRoutes");
app.use("/api/professional-levels", professionalLevelRoutes);

const keywordRoutes = require("./routes/keywordRoutes");
app.use("/api/keywords", keywordRoutes);

const jobRoutes = require("./routes/jobRoutes");
app.use("/api/jobs", jobRoutes);

const jobAlertRoutes = require("./routes/jobAlertRoutes");
app.use("/api/job-alerts", jobAlertRoutes);

const relationRoutes = require("./routes/relationRoutes");
app.use("/api/relations", relationRoutes);

const viewedJobRoutes = require("./routes/viewedJobRoutes");
app.use("/api/viewed-jobs", viewedJobRoutes);

const bookmarkRoutes = require("./routes/bookmarkRoutes");
app.use("/api/bookmarks", bookmarkRoutes);

const companyRoutes = require("./routes/companyRoutes");
app.use("/api/companies", companyRoutes);

const metricRoutes = require("./routes/metricRoutes");
app.use("/api/metrics", metricRoutes);

const fileRoutes = require("./routes/fileRoutes");
app.use("/api/files", fileRoutes);

const contactRequestRoutes = require("./routes/contactRequestRoutes");
app.use("/api/contact-requests", contactRequestRoutes);

const pushSubscriptionRoutes = require("./routes/pushSubscriptionRoutes");
app.use("/api/subscribe-for-notifications", pushSubscriptionRoutes);

const keyRoutes = require("./routes/keyRoutes");
app.use("/api/keys", keyRoutes);

const permissionRoutes = require("./routes/permissionRoutes");
app.use("/api/permissions", permissionRoutes);

const userRoutes = require("./routes/userRoutes");
app.use("/api/users", userRoutes);

const PORT = process.env.APPLICATION_PORT || 5000;
app.listen(PORT, () => console.log(`🚀 Server running on port ${PORT}`));

