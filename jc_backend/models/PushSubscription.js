const mongoose = require("mongoose");

const pushSubscriptionSchema = new mongoose.Schema(
  {
    userId: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "User", // optional if you have a User model
      required: false,
    },
    role: {
      type: String,
      enum: ["student", "college"],
      required: true,
    },
    endpoint: {
      type: String,
      required: true,
      unique: true, // ensures each endpoint is stored once
    },
    expirationTime: {
      type: Date,
      default: null,
    },
    keys: {
      p256dh: { type: String, required: true },
      auth: { type: String, required: true },
    },
    platform: {
      type: String,
      enum: ["android", "ios", "desktop", "unknown"],
      required: true,
    },
  },
  {
    versionKey: false,
    timestamps: true, // ✅ this automatically adds createdAt & updatedAt
  }
);

module.exports = mongoose.model("PushSubscription", pushSubscriptionSchema);
