const mongoose = require('mongoose');

// Define the Schema
const profileSchema = new mongoose.Schema({
    link: {
        type: String,
        required: true,
        trim: true,
        unique: true // Assuming the link should be unique for each profile
    },
    company: {
        type: mongoose.Schema.Types.ObjectId,
        ref: 'Company', // Assumes you have a 'Company' model to reference
        required: true
    },
    name: {
        type: String,
        required: true,
        trim: true
    },
    resume_found: {
        type: Boolean,
        default: false // Set a default value since the field is a boolean flag
    },
    // Written by jc_scripts/core/linkedin/peoples/referral_messenger.py
    // directly via pymongo today (bypassing this schema entirely), and now
    // also by clientController.js#submitOutreachEvent for messages sent
    // from a student's own desktop app. Declared here so Mongoose's
    // strict-mode schema doesn't silently drop them on that second path.
    referral_messaged: { type: Boolean, default: false },
    referral_messaged_at: { type: Date, default: null },
    referral_message_error: { type: String, default: "" }
}, {
    timestamps: true 
});


module.exports = mongoose.model('Profile', profileSchema);;