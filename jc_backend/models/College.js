const mongoose = require("mongoose");

const collegeSchema = new mongoose.Schema({
  name: { type: String, required: true },
  college_website: String,
  address_line1: String,
  address_line2: String,
  city: String,
  state: String,
  zip_code: String,
  country: String,
  email: String,
  contact: String,
  poc_name: String,
  poc_number: String,
  range_of_number_of_students: String,
});

module.exports = mongoose.model("College", collegeSchema);
