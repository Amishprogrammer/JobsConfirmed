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
    }
}, {
    timestamps: true 
});


module.exports = mongoose.model('Profile', profileSchema);;