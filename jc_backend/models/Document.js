const mongoose = require("mongoose");

const documentSchema = new mongoose.Schema(
  {
    filename: { type: String, required: true },
    key: { type: String, required: true, unique: true }, // S3/MinIO object key
    mimeType: { type: String, required: true },
    size: { type: Number, required: true }, // in bytes
    storageBucket: { type: String, required: true }, // bucket name
    owner: { type: mongoose.Schema.Types.ObjectId, ref: "User" }, // optional: uploader
    college: { type: mongoose.Schema.Types.ObjectId, ref: "College" }, // optional: tenant
  },
  { timestamps: true } // adds createdAt and updatedAt
);

module.exports = mongoose.model("Document", documentSchema);
