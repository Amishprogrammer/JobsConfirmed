const mongoose = require('mongoose');

const companySchema = new mongoose.Schema({
    // 1. Basic Info
    company_name: {
        type: String,
        required: true,
        trim: true
    },
    company_link: {
        type: String,
        trim: true
    },
    source: {
        type: String,
        trim: true,
        enum: ['LinkedIn', 'Other']
    },

    // 2. Company Details
    employees: {
        type: String, // Storing as String to handle ranges like "10K+"
        trim: true
    },
    followers: {
        type: String, // Storing as String to handle abbreviations like "11M"
        trim: true
    },
    industry: {
        type: String,
        trim: true
    },
    location: {
        type: String,
        trim: true
    }
}, {
    timestamps: true 
});

module.exports = mongoose.model('Company', companySchema);