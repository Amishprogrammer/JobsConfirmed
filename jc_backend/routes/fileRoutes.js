const express = require("express");
const multer = require("multer");
const { uploadFile } = require("../service/uploadService");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

const upload = multer({ storage: multer.memoryStorage() });

router.post("/upload-file", validateAuth, upload.single("file"), async (req, res) => {
  try {
    const { buffer, mimetype, originalname } = req.file;
    const response = await uploadFile(buffer, originalname, mimetype, process.env.MINIO_BUCKET_NAME);
    res.json({ success: true, url: response.url });
  } catch (err) {
    console.error("Upload error:", err);
    res.status(500).json({ error: "Failed to upload file" });
  }
});

module.exports = router;
