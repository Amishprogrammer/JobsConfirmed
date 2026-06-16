function stripMongoOperators(value) {
  if (value === null || value === undefined) return value;
  if (Array.isArray(value)) return value.map(stripMongoOperators);
  if (typeof value === "object") {
    const cleaned = {};
    for (const key of Object.keys(value)) {
      if (key.startsWith("$") || key.includes(".")) continue;
      cleaned[key] = stripMongoOperators(value[key]);
    }
    return cleaned;
  }
  return value;
}

function sanitizeRequest(req, _res, next) {
  if (req.body) req.body = stripMongoOperators(req.body);
  if (req.params) req.params = stripMongoOperators(req.params);

  if (req.query) {
    const cleaned = stripMongoOperators(req.query);
    Object.keys(req.query).forEach((k) => delete req.query[k]);
    Object.assign(req.query, cleaned);
  }
  return next();
}

module.exports = sanitizeRequest;
