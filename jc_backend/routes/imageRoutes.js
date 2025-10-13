const express = require("express");
const router = express.Router();
const multer = require("multer");
const path = require("path");
const { uploadImage } = require("../controllers/imageController");
const validateAuth = require("../middleware/authMiddleware");

const storage = multer.diskStorage({
  destination: "./uploads/",
  filename: (req, file, cb) => {
    cb(null, Date.now() + path.extname(file.originalname));
  },
});

const upload = multer({ storage });

router.post("/upload-image", validateAuth, upload.single("file"), uploadImage);

module.exports = router;
