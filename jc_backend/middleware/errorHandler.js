const isProd = process.env.NODE_ENV === "production";

function notFoundHandler(req, res) {
  res.status(404).json({ message: "Route not found" });
}

function globalErrorHandler(err, req, res, _next) {
  const status = err.status || err.statusCode || 500;
  const payload = {
    message: err.message || "Internal server error",
  };
  if (!isProd && err.stack) payload.stack = err.stack;
  if (status >= 500) {
    console.error("[error]", req.method, req.originalUrl, err);
  }
  res.status(status).json(payload);
}

module.exports = { notFoundHandler, globalErrorHandler };
