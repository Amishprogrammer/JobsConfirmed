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
    contact: { type: String, required: true },

    // Point of Contact
    poc_name: { type: String, required: true },
    poc_number: { type: String, required: true },

    student_limit: { type: Number, required: true },
    keyword_limit: { type: Number, required: true },

    // Exactly one College should ever have this set — the synthetic
    // tenant used for accounts with no real college above them (the
    // platform superadmin today; individual, self-serve accounts once
    // that signup flow exists). Lets User.college / Student.college stay
    // required, rather than opening that up schema-wide for a case that
    // is 1 row, not a nullable column. Enforced procedurally by
    // scripts/seed-default-college.js's find-or-create, not a unique
    // index — a second true value here would be a seed-script bug, not
    // a constraint anything else depends on.
    is_platform_default: { type: Boolean, default: false, index: true },
  },
  { timestamps: true }
);

module.exports = mongoose.model("College", collegeSchema);
