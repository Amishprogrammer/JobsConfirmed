const PushSubscription = require("../models/PushSubscription");

exports.saveSubscription = async (req, res) => {
  try {
    const { platform, newSubscription } = req.body;

    if (!newSubscription.endpoint) {
      return res.status(400).json({ error: "Invalid subscription" });
    }

    const existing = await PushSubscription.findOne({
      $or: [
        { endpoint: newSubscription.endpoint }, // match by endpoint
        { userId: req.user.id }, // match by user
      ],
    });

    if (existing && existing.endpoint === newSubscription.endpoint) {
      return res.status(200).json({ message: "Already subscribed" });
    }

    if (existing && existing.userId.toString() === req.user.id.toString()) {
      existing.endpoint = newSubscription.endpoint;
      existing.keys = newSubscription.keys;
      existing.expirationTime = newSubscription.expirationTime;
      existing.platform = platform;
      await existing.save();
      return res.status(200).json({ message: "Subscription updated" });
    }

    newSubscription.userId = req.user.id;
    newSubscription.role = req.user.role;
    newSubscription.platform = platform;

    const newSub = new PushSubscription(newSubscription);
    await newSub.save();

    res.status(201).json({ message: "Subscription saved successfully" });
  } catch (err) {
    console.error("Error saving subscription:", err);
    res.status(500).json({ error: "Failed to save subscription" });
  }
};
