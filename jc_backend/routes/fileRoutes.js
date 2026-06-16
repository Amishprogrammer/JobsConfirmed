const express = require("express");
const multer = require("multer");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

const MAX_UPLOAD_BYTES = parseInt(process.env.MAX_UPLOAD_BYTES || "10485760", 10);
const ALLOWED_MIME_TYPES = new Set([
  "application/pdf",
  "application/msword",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "image/jpeg",
  "image/png",
  "image/webp",
]);

const upload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: MAX_UPLOAD_BYTES, files: 1 },
  fileFilter: (req, file, cb) => {
    if (!ALLOWED_MIME_TYPES.has(file.mimetype)) {
      return cb(new Error(`Unsupported file type: ${file.mimetype}`));
    }
    return cb(null, true);
  },
});
const { uploadFileHandler, getFileHandler } = require("../controllers/fileController");

router.post("/upload-file", validateAuth, upload.single("file"), uploadFileHandler);
router.get("/get-file/:id", validateAuth, getFileHandler);
module.exports = router;
