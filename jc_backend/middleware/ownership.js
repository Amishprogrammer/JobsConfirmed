// Shared multi-tenant authorization helpers.
//
// The app is multi-tenant by `college`. Authentication (validateAuth) only
// proves *who* the caller is; these helpers prove the caller may act on a
// *particular college's* resources. `req.user.dbUser` is the freshly-loaded
// User (role + college) attached by authMiddleware — it is authoritative over
// the JWT claims, so authorization decisions read from it.

// Returns true if the caller may act on resources belonging to `collegeId`.
// Admins may act on any college; everyone else only on their own.
function ensureSameCollege(req, collegeId) {
  if (!req.user) return false;
  if (req.user.role === "admin") return true;
  const userCollege = req.user.dbUser?.college?.toString();
  return Boolean(userCollege) && collegeId != null && userCollege === String(collegeId);
}

// Express middleware: 403 unless the caller owns the college named by the
// given route param (defaults to :college_id).
function requireSameCollege(paramName = "college_id") {
  return (req, res, next) => {
    if (!ensureSameCollege(req, req.params[paramName])) {
      return res.status(403).json({ message: "Forbidden" });
    }
    return next();
  };
}

module.exports = { ensureSameCollege, requireSameCollege };
