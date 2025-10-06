const mongoose = require("mongoose");

const collegeSchema = new mongoose.Schema(
  {
    name: { type: String, required: true, trim: true },
    college_website: { type: String, required: true },

    // Location (linked to other collections)
    country: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Country",
      required: true,
    },
    state: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "State",
      required: true,
    },
    city: { type: mongoose.Schema.Types.ObjectId, ref: "City", required: true },

    // Address
    address_line1: { type: String, required: true },
    address_line2: { type: String, required: true },
    zip_code: { type: String, required: true },

    // Contact info
    email: { type: String, required: true, unique: true },
    contact: { type: String, required: true },

    // Point of Contact
    poc_name: { type: String, required: true },
    poc_number: { type: String, required: true },

    // Student Range (linked to student_ranges collection)
    range_of_number_of_students: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "StudentRange",
      required: true,
    },

    // Auth
    password: { type: String, required: true },

    // Verification
    isVerified: { type: Boolean, default: false },
    token: { type: String, required: true },
  },
  { timestamps: true }
);

module.exports = mongoose.model("College", collegeSchema);
