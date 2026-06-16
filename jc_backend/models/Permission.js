const mongoose = require("mongoose");

const permissionSchema = new mongoose.Schema(
  {
    key: { type: String, required: true, unique: true, trim: true },
    name: { type: String, required: true, unique: true, trim: true },
    type: { type: String, enum: ["basic", "addon"], required: true },
    role: { type: String, enum: ["student", "college", "all"], required: true },
    description: { type: String, default: "" },
  },
  { timestamps: true }
);

module.exports = mongoose.model("Permission", permissionSchema);