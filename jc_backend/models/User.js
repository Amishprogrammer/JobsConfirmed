const mongoose = require("mongoose");

const USER_ROLES = ["student", "college", "admin"];

const userSchema = new mongoose.Schema(
  {
    name: { type: String, required: true, trim: true, maxlength: 100 },
    email: {
      type: String,
      required: true,
      unique: true,
      lowercase: true,
      trim: true,
      match: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
    },
    password: { type: String, required: true },
    role: { type: String, enum: USER_ROLES, required: true, index: true },
    college: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "College",
      required: true,
      index: true,
    },
    isVerified: { type: Boolean, default: false },
    isBlocked: { type: Boolean, default: false },
    permissions: { type: [String], default: [] },
    team_scope: {
      type: [{ type: mongoose.Schema.Types.ObjectId, ref: "Branch" }],
      default: [],
    },
    token: { type: String },
    forceLogout: { type: Boolean, default: false },
    lastLoginAt: { type: Date },
    failedLoginAttempts: { type: Number, default: 0 },
    lockedUntil: { type: Date },
  },
  { timestamps: true }
);

userSchema.index({ college: 1, role: 1 });

module.exports = mongoose.model("User", userSchema);
