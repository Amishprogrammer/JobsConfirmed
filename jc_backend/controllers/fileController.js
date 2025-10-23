const os = require("os");
const { s3, uploadFile, getFile } = require("../service/uploadService");
const Document = require("../models/Document");
const {  } = require("@aws-sdk/client-s3");

function getLocalIP() {
  const interfaces = os.networkInterfaces();
  for (const name of Object.keys(interfaces)) {
    for (const iface of interfaces[name]) {
      if (iface.family === "IPv4" && !iface.internal) {
        return iface.address;
      }
    }
  }
  return "127.0.0.1"; // fallback
}

const localIP = getLocalIP();

exports.uploadFileHandler = async (req, res) => {
  try {
    const { buffer, originalname, mimetype } = req.file;
    const result = await uploadFile(buffer, originalname, mimetype, process.env.MINIO_BUCKET_NAME || "jobsconfirmed");
    const { key, mimeType, fileName } = result;
    // Save document metadata to MongoDB
    const document = new Document({
      filename: fileName,
      key,
      mimeType,
      size: buffer.length,
      storageBucket: process.env.MINIO_BUCKET_NAME || "jobsconfirmed",
    });
    await document.save();

    const url = `${process.env.BASE_URL}/api/files/get-file/${document._id}`;
    res.json({ success: true, url, key, mimeType, fileName });
  } catch (err) {
    console.error("Upload failed:", err);
    res.status(500).json({ error: "Upload failed" });
  }
}

exports.getFileHandler = async (req, res) => {
  try {
    const documentId = req.params.id;
    const document = await Document.findById(documentId);
    if (!document) {
      return res.status(404).json({ error: "File not found" });
    }
    const data = await getFile(document.storageBucket, document.key);
    res.setHeader("Content-Type", document.mimeType);
    res.setHeader("Content-Disposition", `inline; filename="${document.filename}"`);

    data.Body.pipe(res);
  } catch (err) {
    console.error("File fetch error:", err);
    res.status(500).json({ error: "Failed to retrieve file" });
  }
}
