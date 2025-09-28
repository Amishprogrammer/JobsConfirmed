const mongoose = require("mongoose");

const loginHistorySchema = new mongoose.Schema(
  {
    userAgent: { type: String },
    platform: { type: String },
    language: { type: String },
    screenWidth: { type: Number },
    screenHeight: { type: Number },
    timezone: { type: String },
    isMobile: { type: Boolean },

    latitude: { type: Number, required: true },
    longitude: { type: Number, required: true },

    role: {
      type: String,
      enum: ["student", "college"],
      required: true,
    },
    student: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Student",
      required: function () {
        return this.role === "student";
      },
    },
    college: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "College",
      required: true,
    },
  },
  { timestamps: true }
);

module.exports = mongoose.model("LoginHistory", loginHistorySchema);
