const College = require("../models/College");
const bcrypt = require("bcryptjs");

exports.getCollegeNames = async (req, res) => {
  try {
    const colleges = await College.find().select("name");
    res.json(colleges);
  } catch (err) {
    res.status(500).json({ error: "Failed to fetch colleges" });
  }
};

exports.registerCollege = async (req, res) => {
  try {
    const {
      name,
      college_website,
      address_line1,
      address_line2,
      city,
      state,
      zip_code,
      country,
      email,
      contact,
      poc_name,
      poc_number,
      range_of_number_of_students,
      password,
    } = req.body;

    if (!name || !email || !password) {
      return res
        .status(400)
        .json({ message: "Name, email, and password are required" });
    }

    // Check if email already exists
    const existing = await College.findOne({ email });
    if (existing) {
      return res
        .status(400)
        .json({ message: "College already registered with this email" });
    }

    // Hash password
    const hashedPassword = await bcrypt.hash(password, 10);

    const college = new College({
      name,
      college_website,
      address_line1,
      address_line2,
      city,
      state,
      zip_code,
      country,
      email,
      contact,
      poc_name,
      poc_number,
      range_of_number_of_students,
      password: hashedPassword,
    });

    await college.save();

    // Don’t return the password in response
    const safeCollege = college.toObject();
    delete safeCollege.password;

    res.status(201).json({
      message: "College registered successfully",
      college: safeCollege,
    });
  } catch (error) {
    res
      .status(500)
      .json({ message: "Error registering college", error: error.message });
  }
};
