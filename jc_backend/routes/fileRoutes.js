const express = require("express");
const router = express.Router();
const multer = require("multer");
const path = require("path");
const { uploadFile } = require("../controllers/fileController");
const validateAuth = require("../middleware/authMiddleware");

const storage = multer.diskStorage({
  destination: "./uploads/",
  filename: (req, file, cb) => {
    cb(null, Date.now() + path.extname(file.originalname));
  },
});

const upload = multer({ storage });

router.post("/upload-file", validateAuth, upload.single("file"), uploadFile);

module.exports = router;
