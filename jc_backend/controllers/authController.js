
exports.validateAuth = (req, res) => {
  res.json({
    message: "Authenticated",
    user: {
      id: req.user.id,
      role: req.user.role,
      email: req.user.email,
      name: req.user.name,
    },
  });
};
