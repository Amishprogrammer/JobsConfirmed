const ContactRequest = require("../models/ContactRequest");

exports.createContactRequest = async (req, res) => {
  try {
    const { name, email, phone, message } = req.body;
    const contactRequest = new ContactRequest({ name, email, phone, message });
    await contactRequest.save();
    res.status(201).json({ message: "Contact request created successfully" });
  } catch (error) {
    res.status(500).json({ message: "Failed to create contact request" });
  }
};
