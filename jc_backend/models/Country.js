const mongoose = require("mongoose");

const countrySchema = new mongoose.Schema(
    {
        name: { type: String, required: true, unique: true },
        short_name: { type: String, required: true, unique: true },
        country_code: { type: [String], required: true },
    },
    { timestamps: true }
);

module.exports = mongoose.model("Country", countrySchema);
