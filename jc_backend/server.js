const express = require("express");
const dotenv = require("dotenv");
const cors = require("cors");
const cookieParser = require("cookie-parser");
const compression = require("compression");
const connectDB = require("./config/dbClient");
const { connectRedis } = require("./config/redisClient");
const buildSecurityHeaders = require("./middleware/securityHeaders");
const sanitizeRequest = require("./middleware/sanitize");
const { globalLimiter, authLimiter, registrationLimiter, uploadLimiter } = require("./middleware/rateLimiter");
const { notFoundHandler, globalErrorHandler } = require("./middleware/errorHandler");

dotenv.config();

const REQUIRED_ENV = ["JWT_SECRET", "MONGO_URI"];
for (const key of REQUIRED_ENV) {
  if (!process.env[key]) {
    console.error(`[startup] Missing required env var: ${key}`);
    process.exit(1);
  }
}

connectDB();

const app = express();

app.disable("x-powered-by");
app.set("trust proxy", process.env.TRUST_PROXY === "true" ? 1 : false);

app.use(buildSecurityHeaders());

const allowedOrigins = [
  process.env.FRONTEND_URI,
  process.env.FRONTEND_URI_LOCALHOST,
  // Ad-hoc share tunnels (cloudflared / ngrok). Comma-separated list of
  // exact origins in .env, e.g.
  //   FRONTEND_URI_TUNNELS=https://foo.trycloudflare.com,https://x.ngrok-free.app
  // Each entry matched literally — keep the list tight (delete unused
  // tunnels when done) to limit CSRF surface.
  ...(process.env.FRONTEND_URI_TUNNELS || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean),
].filter(Boolean);

app.use(
  cors({
    origin: (origin, cb) => {
      if (!origin || allowedOrigins.includes(origin)) return cb(null, true);
      return cb(new Error("CORS: origin not allowed"));
    },
    credentials: true,
    methods: ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allowedHeaders: ["Content-Type", "Authorization", "Key"],
  })
);

app.use(compression());
app.use(express.json({ limit: process.env.JSON_BODY_LIMIT || "1mb" }));
app.use(express.urlencoded({ extended: true, limit: "1mb" }));
app.use(cookieParser());
app.use(sanitizeRequest);
app.use(globalLimiter);

(async () => {
  try {
    await connectRedis();
  } catch (err) {
    console.error("[redis] connection failed:", err.message);
  }
})();

app.get("/health", (req, res) => {
  res.status(200).json({ status: "ok", uptime: process.uptime() });
});

const authRoutes = require("./routes/authRoutes");
app.use("/api/auth", authLimiter, authRoutes);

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
app.use("/api/files", uploadLimiter, fileRoutes);

const contactRequestRoutes = require("./routes/contactRequestRoutes");
app.use("/api/contact-requests", registrationLimiter, contactRequestRoutes);

const pushSubscriptionRoutes = require("./routes/pushSubscriptionRoutes");
app.use("/api/subscribe-for-notifications", pushSubscriptionRoutes);

// NOTE: /api/keys (get-public-key) was removed — it shipped a symmetric AES key
// to any authenticated client. LinkedIn credentials are now encrypted server-side.

const permissionRoutes = require("./routes/permissionRoutes");
app.use("/api/permissions", permissionRoutes);

const userRoutes = require("./routes/userRoutes");
app.use("/api/users", userRoutes);

try {
  const branchRoutes = require("./routes/branchRoutes");
  app.use("/api/branches", branchRoutes);
} catch (_) {
  // Branches feature is optional — only mount if file exists.
}

app.use(notFoundHandler);
app.use(globalErrorHandler);

const PORT = process.env.APPLICATION_PORT || 5000;
const server = app.listen(PORT, () => {
  console.log(`🚀 Server running on port ${PORT} (NODE_ENV=${process.env.NODE_ENV || "development"})`);
});

const shutdown = (signal) => {
  console.log(`\n[${signal}] graceful shutdown initiated…`);
  server.close(() => {
    console.log("[shutdown] http server closed");
    process.exit(0);
  });
  setTimeout(() => process.exit(1), 10000).unref();
};
process.on("SIGTERM", () => shutdown("SIGTERM"));
process.on("SIGINT", () => shutdown("SIGINT"));
