const express = require("express");
const multer = require("multer");
const validateAuth = require("../middleware/authMiddleware");

const router = express.Router();

const upload = multer({ storage: multer.memoryStorage() });
const { uploadFileHandler, getFileHandler } = require("../controllers/fileController");

router.post("/upload-file", validateAuth, upload.single("file"), uploadFileHandler);
router.get("/get-file/:id", getFileHandler);
module.exports = router;
