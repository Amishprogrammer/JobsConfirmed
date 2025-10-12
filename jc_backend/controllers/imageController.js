const path = require("path");

exports.uploadImage = (req, res) => {
  if (!req.file) {
    return res.status(400).json({ error: "No file uploaded" });
  }

  const fileUrl = `${process.env.FRONTEND_URI}/api/uploads/${req.file.filename}`;

  res.json({ url: fileUrl });
};