const mongoose = require("mongoose");

const USER_ROLES = ["student", "college", "admin"];

const userSchema = new mongoose.Schema(
  {
    name: { type: String, required: true },
    email: { type: String, required: true, unique: true },
    password: { type: String, required: true },
    role: { type: String, enum: USER_ROLES, required: true },
    college: { type: mongoose.Schema.Types.ObjectId, ref: "College", required: true },
    isVerified: { type: Boolean, default: false },
    isBlocked: { type: Boolean, default: false },
    permissions: [{ type: String }, { default: [] }],
    token: { type: String },
    forceLogout: { type: Boolean, default: false },
  },
  { timestamps: true }
);

module.exports = mongoose.model("User", userSchema);
